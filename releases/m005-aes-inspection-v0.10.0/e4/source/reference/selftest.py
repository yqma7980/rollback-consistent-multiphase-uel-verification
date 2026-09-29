"""Local-only reference checks; every invocation preserves a new JSON record."""

import sys

sys.dont_write_bytecode = True

import hashlib
import io
import json
import math
import platform
from datetime import datetime, timezone
from pathlib import Path
import time
import unittest
import uuid

import numpy as np

from j2_reference import constrained_axial_monotonic, update


HERE = Path(__file__).resolve().parent
E, NU, SY, H = 210000.0, 0.3, 250.0, 2000.0
G = E / (2.0 * (1.0 + NU))
K = E / (3.0 * (1.0 - 2.0 * NU))
ZERO = [0.0] * 6

# Frozen screens and amplitudes: no outcome-dependent case or tolerance tuning.
SCREENS = {
    "normalized_stress_error": 1e-8,
    "alpha_absolute_error": 1e-10,
    "plastic_component_absolute_error": 1e-11,
    "plastic_trace_absolute": 1e-12,
    "normalized_yield_violation": 1e-10,
    "plastic_flow_norm_absolute_error": 1e-11,
}
AXIAL_MONOTONIC = [0.0, 0.0005, 0.002, 0.004, 0.006]
AXIAL_REVERSE = [0.0, 0.0005, 0.006, 0.0055, 0.003, 0.001, -0.003, 0.002]
MIXED_SHEAR_VOLUME = [
    (0.0, 0.0), (0.0002, 0.0005), (0.0006, 0.006),
    (0.0010, 0.0055), (0.0004, 0.0), (-0.0003, -0.006), (0.0, 0.003),
]
METRICS = {}
HISTORIES = {}


def strain_tensor(values):
    a, b, c, d, e, f = values
    return np.array([[a, d / 2.0, e / 2.0],
                     [d / 2.0, b, f / 2.0], [e / 2.0, f / 2.0, c]])


def tensor_vector(tensor, engineering=False):
    factor = 2.0 if engineering else 1.0
    return [float(tensor[0, 0]), float(tensor[1, 1]), float(tensor[2, 2]),
            float(factor * tensor[0, 1]), float(factor * tensor[0, 2]),
            float(factor * tensor[1, 2])]


def scalar_axial_step(strain, axial_plastic, alpha):
    # On this path plastic11=p, plastic22=plastic33=-p/2, signed q=2Ge-3Gp.
    signed_trial = 2.0 * G * strain - 3.0 * G * axial_plastic
    excess = abs(signed_trial) - (SY + H * alpha)
    increment = max(0.0, excess / (3.0 * G + H))
    axial_plastic += math.copysign(increment, signed_trial)
    alpha += increment
    signed_q = 2.0 * G * strain - 3.0 * G * axial_plastic
    pressure = K * strain
    return {
        "stress": [pressure + 2.0 * signed_q / 3.0,
                   pressure - signed_q / 3.0, pressure - signed_q / 3.0, 0.0, 0.0, 0.0],
        "plastic": [axial_plastic, -axial_plastic / 2.0, -axial_plastic / 2.0,
                    0.0, 0.0, 0.0],
        "alpha": alpha,
    }


def scalar_shear_step(gamma, plastic_gamma, alpha, volume_strain=0.0, shear_index=3):
    trial_tau = G * (gamma - plastic_gamma)
    increment = max(0.0, (math.sqrt(3.0) * abs(trial_tau) - (SY + H * alpha))
                    / (3.0 * G + H))
    plastic_gamma += math.copysign(math.sqrt(3.0) * increment, trial_tau)
    stress = [3.0 * K * volume_strain] * 3 + [0.0] * 3
    stress[shear_index] = G * (gamma - plastic_gamma)
    plastic = [0.0] * 6
    plastic[shear_index] = plastic_gamma
    return {"stress": stress, "plastic": plastic, "alpha": alpha + increment}


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.records = []
        self.metrics = {}

    def tearDown(self):
        METRICS[self._testMethodName] = self.metrics
        HISTORIES[self._testMethodName] = self.records

    def metric(self, name, value):
        value = float(value)
        self.assertTrue(math.isfinite(value), name)
        self.metrics[name] = max(value, self.metrics.get(name, 0.0))

    def compare(self, actual, expected):
        error = float(np.linalg.norm(np.array(actual["stress"]) - expected["stress"]))
        normalized = error / max(SY, float(np.linalg.norm(expected["stress"])))
        alpha_error = abs(actual["alpha"] - expected["alpha"])
        plastic_error = float(np.max(np.abs(np.array(actual["plastic"]) - expected["plastic"])))
        self.metric("normalized_stress_error", normalized)
        self.metric("alpha_absolute_error", alpha_error)
        self.metric("plastic_component_absolute_error", plastic_error)
        self.assertLessEqual(normalized, SCREENS["normalized_stress_error"])
        self.assertLessEqual(alpha_error, SCREENS["alpha_absolute_error"])
        self.assertLessEqual(plastic_error, SCREENS["plastic_component_absolute_error"])

    def invariants(self, actual, old_plastic=ZERO, old_alpha=0.0, sy=SY, hardening=H):
        self.assertEqual(set(actual), {"stress", "plastic", "alpha", "yield_residual"})
        self.assertIsInstance(actual["stress"], list)
        self.assertIsInstance(actual["plastic"], list)
        self.assertEqual(len(actual["stress"]), 6)
        self.assertEqual(len(actual["plastic"]), 6)
        for value in [*actual["stress"], *actual["plastic"], actual["alpha"], actual["yield_residual"]]:
            self.assertIsInstance(value, float)
            self.assertTrue(math.isfinite(value))
        trace = abs(sum(actual["plastic"][:3]))
        increment = actual["alpha"] - old_alpha
        plastic_delta = strain_tensor(np.array(actual["plastic"]) - old_plastic)
        equivalent_increment = math.sqrt(2.0 / 3.0 * float(np.sum(plastic_delta**2)))
        flow_error = abs(equivalent_increment - increment)
        s = np.array(actual["stress"])
        # Independent six-component q calculation, with physical shear stresses.
        q = math.sqrt(0.5 * ((s[0] - s[1])**2 + (s[1] - s[2])**2 + (s[2] - s[0])**2)
                      + 3.0 * float(np.dot(s[3:], s[3:])))
        radius = sy + hardening * actual["alpha"]
        normalized_yield = max(0.0, q - radius) / max(SY, radius)
        self.metric("plastic_trace_absolute", trace)
        self.metric("normalized_yield_violation", normalized_yield)
        self.metric("plastic_flow_norm_absolute_error", flow_error)
        self.assertLessEqual(trace, SCREENS["plastic_trace_absolute"])
        self.assertGreaterEqual(increment, 0.0)
        self.assertLessEqual(normalized_yield, SCREENS["normalized_yield_violation"])
        self.assertLessEqual(flow_error, SCREENS["plastic_flow_norm_absolute_error"])
        self.assertAlmostEqual(actual["yield_residual"], q - radius, delta=1e-9)
        if increment > 1e-12:
            self.assertLessEqual(abs(q - radius) / max(SY, radius), 1e-10)

    def record(self, strain, result):
        self.records.append({"strain": list(map(float, strain)), **result})

    def test_hydrostatic_tension_compression(self):
        for dilatation in (0.0, 0.0002, -0.002, 0.02):
            strain = [dilatation] * 3 + [0.0] * 3
            result = update(strain, ZERO, 0.0)
            self.compare(result, {"stress": [3.0 * K * dilatation] * 3 + [0.0] * 3,
                                  "plastic": ZERO, "alpha": 0.0})
            self.invariants(result)
            self.assertEqual(result["yield_residual"], -SY)
            self.record(strain, result)

    def test_elastic_mixed_six_components(self):
        strain = np.array([1e-4, -4e-5, 2e-5, 5e-5, -7e-5, 9e-5])
        lame = E * NU / ((1.0 + NU) * (1.0 - 2.0 * NU))
        expected_stress = list(2.0 * G * strain[:3] + lame * sum(strain[:3]))
        expected_stress.extend(G * strain[3:])
        result = update(strain, ZERO, 0.0)
        self.compare(result, {"stress": expected_stress, "plastic": ZERO, "alpha": 0.0})
        self.invariants(result)
        self.assertLess(result["yield_residual"], 0.0)
        self.record(strain, result)

    def test_monotonic_axial_closed_form_both_signs(self):
        for sign in (1.0, -1.0):
            plastic, alpha = ZERO, 0.0
            for amplitude in AXIAL_MONOTONIC:
                axial = sign * amplitude
                strain = [axial, 0.0, 0.0, 0.0, 0.0, 0.0]
                expected = constrained_axial_monotonic(axial)
                result = update(strain, plastic, alpha)
                self.compare(result, expected)
                self.compare(update(strain, ZERO, 0.0), expected)
                self.invariants(result, plastic, alpha)
                self.record(strain, result)
                plastic, alpha = result["plastic"], result["alpha"]
            self.assertGreater(alpha, 0.0)

    def test_pure_shear_all_planes_both_signs(self):
        for index in (3, 4, 5):
            for sign in (1.0, -1.0):
                plastic, alpha = ZERO, 0.0
                scalar_plastic, scalar_alpha = 0.0, 0.0
                for amplitude in (0.0, 0.0002, 0.002, 0.006):
                    gamma = sign * amplitude
                    strain = [0.0] * 6
                    strain[index] = gamma
                    expected = scalar_shear_step(gamma, scalar_plastic, scalar_alpha, shear_index=index)
                    result = update(strain, plastic, alpha)
                    self.compare(result, expected)
                    self.invariants(result, plastic, alpha)
                    self.record(strain, result)
                    scalar_plastic, scalar_alpha = expected["plastic"][index], expected["alpha"]
                    plastic, alpha = result["plastic"], result["alpha"]
                self.assertGreater(alpha, 0.0)

    def test_axial_unload_and_reverse_yield(self):
        plastic, alpha = ZERO, 0.0
        scalar_plastic, scalar_alpha = 0.0, 0.0
        for index, axial in enumerate(AXIAL_REVERSE):
            strain = [axial, 0.0, 0.0, 0.0, 0.0, 0.0]
            expected = scalar_axial_step(axial, scalar_plastic, scalar_alpha)
            result = update(strain, plastic, alpha)
            self.compare(result, expected)
            self.invariants(result, plastic, alpha)
            if index == 3:
                self.assertEqual(result["plastic"], plastic)
                self.assertEqual(result["alpha"], alpha)
                self.assertLess(result["yield_residual"], 0.0)
            if index == 5:
                self.assertGreater(result["alpha"], alpha)
                self.assertLess(result["stress"][0] - result["stress"][1], 0.0)
            self.record(strain, result)
            scalar_plastic, scalar_alpha = expected["plastic"][0], expected["alpha"]
            plastic, alpha = result["plastic"], result["alpha"]

    def test_fixed_mixed_volume_shear_unload_reverse(self):
        plastic, alpha = ZERO, 0.0
        scalar_plastic, scalar_alpha = 0.0, 0.0
        for index, (volume, gamma) in enumerate(MIXED_SHEAR_VOLUME):
            strain = [volume] * 3 + [gamma, 0.0, 0.0]
            expected = scalar_shear_step(gamma, scalar_plastic, scalar_alpha, volume)
            result = update(strain, plastic, alpha)
            self.compare(result, expected)
            self.invariants(result, plastic, alpha)
            if index == 3:
                self.assertEqual(result["alpha"], alpha)
                self.assertEqual(result["plastic"], plastic)
            if index == 5:
                self.assertGreater(result["alpha"], alpha)
                self.assertLess(result["stress"][3], 0.0)
            self.record(strain, result)
            scalar_plastic, scalar_alpha = expected["plastic"][3], expected["alpha"]
            plastic, alpha = result["plastic"], result["alpha"]

    def test_nonproportional_flow_and_trace_zero(self):
        path = [
            [0.006, -0.001, 0.002, 0.004, -0.003, 0.002],
            [-0.002, 0.004, 0.001, -0.005, 0.006, -0.003],
            [0.002, -0.003, 0.004, 0.003, 0.002, 0.006],
        ]
        plastic, alpha = ZERO, 0.0
        for strain in path:
            result = update(strain, plastic, alpha)
            self.invariants(result, plastic, alpha)
            delta = strain_tensor(np.array(result["plastic"]) - plastic)
            stress = np.array([[result["stress"][0], result["stress"][3], result["stress"][4]],
                               [result["stress"][3], result["stress"][1], result["stress"][5]],
                               [result["stress"][4], result["stress"][5], result["stress"][2]]])
            dev = stress - np.trace(stress) / 3.0 * np.eye(3)
            q = math.sqrt(1.5 * float(np.sum(dev**2)))
            np.testing.assert_allclose(delta, 1.5 * (result["alpha"] - alpha) * dev / q,
                                       rtol=1e-10, atol=1e-12)
            elastic = strain_tensor(strain) - strain_tensor(result["plastic"])
            hooke = 2.0 * G * elastic + (K - 2.0 * G / 3.0) * np.trace(elastic) * np.eye(3)
            np.testing.assert_allclose(stress, hooke, rtol=1e-12, atol=1e-9)
            self.record(strain, result)
            plastic, alpha = result["plastic"], result["alpha"]

    def test_rotation_covariance(self):
        # Rotation mixes normal and all shear slots without using library helpers.
        axis = np.array([1.0, 2.0, 3.0]) / math.sqrt(14.0)
        x, y, z = axis
        skew = np.array([[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]])
        angle = 0.61
        rotation = np.eye(3) + math.sin(angle) * skew + (1.0 - math.cos(angle)) * (skew @ skew)
        base_state = update([0.004, 0.0, 0.0, 0.002, 0.0, -0.001], ZERO, 0.0)
        strain = [0.001, 0.003, -0.002, -0.004, 0.003, 0.002]
        base = update(strain, base_state["plastic"], base_state["alpha"])
        rotate = lambda t: rotation @ t @ rotation.T
        rotated_strain = tensor_vector(rotate(strain_tensor(strain)), True)
        rotated_old = tensor_vector(rotate(strain_tensor(base_state["plastic"])), True)
        result = update(rotated_strain, rotated_old, base_state["alpha"])
        s = base["stress"]
        stress_tensor = np.array([[s[0], s[3], s[4]], [s[3], s[1], s[5]], [s[4], s[5], s[2]]])
        expected = {"stress": tensor_vector(rotate(stress_tensor)),
                    "plastic": tensor_vector(rotate(strain_tensor(base["plastic"])), True),
                    "alpha": base["alpha"]}
        self.compare(result, expected)
        self.invariants(result, rotated_old, base_state["alpha"])
        self.record(rotated_strain, result)

    def test_pressure_shift_after_plastic_loading(self):
        state = update([0.006, 0.0, 0.0, 0.002, -0.001, 0.0], ZERO, 0.0)
        strain = [0.001, -0.002, 0.002, -0.003, 0.002, 0.004]
        base = update(strain, state["plastic"], state["alpha"])
        shifted_strain = np.array(strain) + [0.003, 0.003, 0.003, 0.0, 0.0, 0.0]
        shifted = update(shifted_strain, state["plastic"], state["alpha"])
        expected = dict(base)
        expected["stress"] = [
            v + (3.0 * K * 0.003 if i < 3 else 0.0) for i, v in enumerate(base["stress"])]
        self.compare(shifted, expected)
        self.invariants(shifted, state["plastic"], state["alpha"])
        self.record(shifted_strain, shifted)

    def test_candidate_does_not_mutate_committed_state(self):
        strain = np.array([0.006, 0.0, 0.0, 0.002, -0.001, 0.0])
        plastic = np.zeros(6)
        strain_copy, plastic_copy = strain.copy(), plastic.copy()
        first = update(strain, plastic, 0.0)
        second = update(strain, plastic, 0.0)
        self.assertEqual(first, second)
        first["plastic"][0] = 123.0
        np.testing.assert_array_equal(strain, strain_copy)
        np.testing.assert_array_equal(plastic, plastic_copy)
        self.assertEqual(second, update(strain, plastic, 0.0))
        # Retrying from the original state is not a commit of the rejected result.
        retry = update(strain / 2.0, plastic, 0.0)
        self.invariants(retry)
        self.record(strain / 2.0, retry)

    def test_exact_yield_boundary_reported_separately(self):
        for factor in (1.0 - 1e-7, 1.0, 1.0 + 1e-7):
            axial = SY / (2.0 * G) * factor
            strain = [axial, 0.0, 0.0, 0.0, 0.0, 0.0]
            result = update(strain, ZERO, 0.0)
            self.compare(result, constrained_axial_monotonic(axial))
            self.invariants(result)
            self.record(strain, result)
        self.assertEqual(self.records[0]["alpha"], 0.0)
        self.assertGreater(self.records[-1]["alpha"], 0.0)

    def test_perfect_plasticity_and_custom_parameters(self):
        for material in ({"H": 0.0}, {"sy": 0.0, "H": 0.0},
                         {"E": 70000.0, "nu": 0.25, "sy": 100.0, "H": 1500.0},
                         {"E": 120000.0, "nu": -0.2, "sy": 50.0, "H": 3000.0}):
            result = update([0.006, 0.0, 0.0, 0.0, 0.0, 0.0], ZERO, 0.0, **material)
            self.compare(result, constrained_axial_monotonic(0.006, **material))
            self.invariants(result, sy=material.get("sy", SY), hardening=material.get("H", H))

    def test_invalid_inputs_fail_explicitly(self):
        bad_calls = [
            lambda: update([0.0] * 5, ZERO, 0.0),
            lambda: update(np.zeros((2, 3)), ZERO, 0.0),
            lambda: update([math.nan] + ZERO[1:], ZERO, 0.0),
            lambda: update(ZERO, [math.inf] + ZERO[1:], 0.0),
            lambda: update(ZERO, [0.001, 0.0, 0.0, 0.0, 0.0, 0.0], 0.001),
            lambda: update(ZERO, ZERO, -0.1),
            lambda: update(ZERO, ZERO, math.nan),
            lambda: update(ZERO, ZERO, 0.0, E=0.0),
            lambda: update(ZERO, ZERO, 0.0, nu=0.5),
            lambda: update(ZERO, ZERO, 0.0, nu=-1.0),
            lambda: update(ZERO, ZERO, 0.0, H=-1.0),
            lambda: update(ZERO, ZERO, 0.0, sy=-1.0),
            lambda: update(ZERO, ZERO, 0.0, E=math.inf),
            lambda: constrained_axial_monotonic(math.inf),
        ]
        for index, call in enumerate(bad_calls):
            with self.subTest(case=index), self.assertRaises(ValueError):
                call()


def source_hashes():
    return {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
            for name in ("j2_reference.py", "selftest.py", "README.md")}


def main():
    start = time.monotonic()
    before = source_hashes()
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(ReferenceTests))
    after = source_hashes()
    passed = result.wasSuccessful() and before == after
    report = {
        "schema_version": 1,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "status": "PASS" if passed else "FAIL",
        "scope": "Local reference self-checks only; NOT full E4 qualification or a research result.",
        "independence": "Established J2 law; separate tensor/bisection code path, no parent imports. "
                        "Not an independent model or team; scalar checks share the same material law.",
        "pending": ["Parent stress/state comparison", "Parent six-column smooth-branch tangent checks",
                    "Native built-in material qualification", "Fault/history experiments"],
        "python": sys.version,
        "python_executable": sys.executable,
        "numpy": np.__version__,
        "platform": platform.platform(),
        "duration_seconds": time.monotonic() - start,
        "tests_run": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skipped": len(result.skipped),
        "frozen_before_run_sha256": before,
        "after_run_sha256": after,
        "source_unchanged": before == after,
        "parent_protocol_sha256": hashlib.sha256((HERE.parent / "PROTOCOL.md").read_bytes()).hexdigest(),
        "screens": SCREENS,
        "fixed_paths": {"axial_monotonic": AXIAL_MONOTONIC, "axial_reverse": AXIAL_REVERSE,
                        "mixed_shear_volume": MIXED_SHEAR_VOLUME},
        "metrics": METRICS,
        "histories": HISTORIES,
        "test_log": stream.getvalue(),
    }
    name = "selftest_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ_") + uuid.uuid4().hex[:8] + ".json"
    destination = HERE / name
    with destination.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2, allow_nan=False)
        output.write("\n")
    print(stream.getvalue(), end="")
    print(json.dumps({"status": report["status"], "tests_run": result.testsRun,
                      "source_unchanged": before == after, "report": str(destination)}))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

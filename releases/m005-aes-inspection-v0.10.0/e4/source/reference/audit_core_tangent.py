"""Separate source-expression audit, NOT a compiled Fortran or Abaqus test.

Transcribes the inspected core tangent only, then differences the independent
tensor/bisection stress API with committed state frozen for every probe.
The reference implementation never imports this audit or the parent core.
"""

import sys

sys.dont_write_bytecode = True

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
import traceback
import uuid

import numpy as np

from j2_reference import update


HERE = Path(__file__).resolve().parent
CORE = HERE.parent / "src" / "j2core.for"
INSPECTED_CORE_SHA256 = "c6ce93664a27f411188e263bdde7b0f3bb3e2821e26414e84681e1c80eefa970"
H_VALUES = [1e-6, 1e-7, 1e-8]
RELATIVE_TOLERANCE = 1e-5
SHEAR_SLOTS = [3, 4, 5]
ZERO = [0.0] * 6
E, NU, SY, H = 210000.0, 0.3, 250.0, 2000.0
G = E / (2.0 * (1.0 + NU))
K = E / (3.0 * (1.0 - 2.0 * NU))


def core_tangent_expression(strain, plastic, alpha):
    """Literal mathematical transcription of inspected J2CORE, not a new oracle."""
    ce = np.zeros((6, 6))
    ce[:3, :3] = K - 2.0 * G / 3.0
    for i in range(3):
        ce[i, i] += 2.0 * G
        ce[i + 3, i + 3] = G
    trial = ce @ (np.array(strain) - plastic)
    deviator = trial.copy()
    deviator[:3] -= np.mean(trial[:3])
    q = float(np.sqrt(1.5 * (np.sum(deviator[:3]**2) + 2.0 * np.sum(deviator[3:]**2))))
    f = q - SY - H * alpha
    if f <= 0.0:
        return ce, f
    dg = f / (3.0 * G + H)
    n = deviator / q
    beta = 3.0 * G * dg / q
    coef = 3.0 * G * (3.0 * G / (3.0 * G + H) - beta)
    pd = np.zeros((6, 6))
    pd[:3, :3] = np.eye(3) - np.ones((3, 3)) / 3.0
    for i in SHEAR_SLOTS:
        pd[i, i] = 0.5
    return ce - 2.0 * G * beta * pd - coef * np.outer(n, n), f


def fixed_cases():
    prior = update([0.006, 0.0, 0.0, 0.0, 0.0, 0.0], ZERO, 0.0)
    mixed_prior = update([0.004, -0.001, 0.0, 0.003, -0.002, 0.001], ZERO, 0.0)
    cases = [
        ("elastic_mixed", [1e-4, -4e-5, 2e-5, 5e-5, -7e-5, 9e-5], ZERO, 0.0),
        ("hydrostatic_elastic", [0.003, 0.003, 0.003, 0.0, 0.0, 0.0], ZERO, 0.0),
        ("axial_plastic", [0.006, 0.0, 0.0, 0.0, 0.0, 0.0], ZERO, 0.0),
        ("axial_elastic_unload", [0.0055, 0.0, 0.0, 0.0, 0.0, 0.0],
         prior["plastic"], prior["alpha"]),
        ("axial_reverse_plastic", [0.001, 0.0, 0.0, 0.0, 0.0, 0.0],
         prior["plastic"], prior["alpha"]),
        ("mixed_plastic_virgin", [0.004, -0.001, 0.002, 0.003, -0.004, 0.005], ZERO, 0.0),
        ("mixed_nonproportional_committed", [-0.002, 0.004, 0.001, -0.005, 0.006, -0.003],
         mixed_prior["plastic"], mixed_prior["alpha"]),
    ]
    for slot in SHEAR_SLOTS:
        for sign in (1.0, -1.0):
            strain = [0.0] * 6
            strain[slot] = sign * 0.006
            cases.append((f"shear_slot_{slot}_sign_{sign:+.0f}", strain, ZERO, 0.0))
    return cases


def check_case(name, strain, plastic, alpha):
    strain = np.array(strain, dtype=float)
    plastic = np.array(plastic, dtype=float)
    frozen_plastic = plastic.copy()
    analytic, base_f = core_tangent_expression(strain, plastic, alpha)
    base_branch = base_f > 0.0
    rows = []
    for step in H_VALUES:
        columns = []
        switches = []
        for column in range(6):
            plus, minus = strain.copy(), strain.copy()
            plus[column] += step
            minus[column] -= step
            _, plus_f = core_tangent_expression(plus, plastic, alpha)
            _, minus_f = core_tangent_expression(minus, plastic, alpha)
            if (plus_f > 0.0) != base_branch or (minus_f > 0.0) != base_branch:
                switches.append(column)
            # Always use fresh copies of exactly the same committed state.
            plus_stress = np.array(update(plus, plastic.copy(), alpha)["stress"])
            minus_stress = np.array(update(minus, plastic.copy(), alpha)["stress"])
            columns.append((plus_stress - minus_stress) / (2.0 * step))
        numerical = np.column_stack(columns)
        error = numerical - analytic
        relative = float(np.linalg.norm(error) / max(1.0, float(np.linalg.norm(analytic))))
        column_errors = [float(np.linalg.norm(error[:, i]) / max(1.0, float(np.linalg.norm(analytic[:, i]))))
                         for i in range(6)]
        rows.append({
            "h": step,
            "branch_changed_columns": switches,
            "relative_frobenius_error": relative,
            "relative_column_errors": column_errors,
            "shear_column_errors": column_errors[3:],
            "finite_difference_matrix": numerical.tolist(),
            "pass": not switches and relative <= RELATIVE_TOLERANCE
                    and max(column_errors) <= RELATIVE_TOLERANCE,
        })
    adjacent = [[rows[i]["h"], rows[i + 1]["h"]] for i in range(len(rows) - 1)
                if rows[i]["pass"] and rows[i + 1]["pass"]]
    symmetry_error = float(np.linalg.norm(analytic - analytic.T) / max(1.0, np.linalg.norm(analytic)))
    state_unchanged = bool(np.array_equal(plastic, frozen_plastic))
    return {
        "name": name,
        "strain": strain.tolist(),
        "committed_plastic": plastic.tolist(),
        "committed_alpha": alpha,
        "trial_yield_residual": base_f,
        "branch": "plastic" if base_branch else "elastic",
        "analytic_matrix": analytic.tolist(),
        "relative_symmetry_error": symmetry_error,
        "probes": rows,
        "passing_adjacent_h_pairs": adjacent,
        "committed_state_unchanged": state_unchanged,
        "pass": bool(adjacent) and symmetry_error <= 1e-12 and state_unchanged,
    }


def boundary_record():
    strain = np.array([SY / (2.0 * G), 0.0, 0.0, 0.0, 0.0, 0.0])
    records = []
    for step in H_VALUES:
        plus, minus = strain.copy(), strain.copy()
        plus[0] += step
        minus[0] -= step
        records.append({"h": step,
                        "plus_trial_residual": core_tangent_expression(plus, ZERO, 0.0)[1],
                        "minus_trial_residual": core_tangent_expression(minus, ZERO, 0.0)[1]})
    return {"name": "virgin_axial_yield_boundary", "strain": strain.tolist(),
            "status": "EXCLUDED_FROM_SMOOTH_DERIVATIVE_SCREEN",
            "reason": "Axial central probes cross the elastic/plastic switching surface.",
            "probes": records}


def source_hashes():
    paths = [HERE / "j2_reference.py", HERE / "audit_core_tangent.py", HERE / "TANGENT_AUDIT.md", CORE]
    return {str(path.relative_to(HERE.parent)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}


def main():
    start = time.monotonic()
    report = {
        "schema_version": 1,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "status": "FAIL",
        "scope": "Source-expression audit vs independent reference FD; NOT compiled Fortran/native qualification.",
        "expected_core_sha256": INSPECTED_CORE_SHA256,
        "h_values": H_VALUES,
        "relative_tolerance": RELATIVE_TOLERANCE,
        "extra_screen": "Each of all six columns must also pass at the same two adjacent h.",
        "python": sys.version,
        "numpy": np.__version__,
        "cases": [],
    }
    try:
        before = source_hashes()
        report["frozen_before_run_sha256"] = before
        actual_hash = hashlib.sha256(CORE.read_bytes()).hexdigest()
        if actual_hash != INSPECTED_CORE_SHA256:
            raise RuntimeError("Core source changed: inspect and re-derive the transcription before rerunning.")
        for case in fixed_cases():
            report["cases"].append(check_case(*case))
        report["switch_boundary_cases"] = [boundary_record()]
        after = source_hashes()
        report["after_run_sha256"] = after
        report["source_unchanged"] = before == after
        report["status"] = "PASS" if before == after and all(case["pass"] for case in report["cases"]) else "FAIL"
    except Exception:
        report["error"] = traceback.format_exc()
    report["duration_seconds"] = time.monotonic() - start
    filename = "tangent_audit_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ_") + uuid.uuid4().hex[:8] + ".json"
    destination = HERE / filename
    with destination.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2, allow_nan=False)
        output.write("\n")
    print(json.dumps({"status": report["status"], "case_count": len(report["cases"]),
                      "report": str(destination)}))
    if "error" in report:
        print(report["error"])
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

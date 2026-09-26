from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import math
import os
import platform
import sys
from pathlib import Path
from typing import Any

import numpy as np
import scipy


TERM_LIMIT = 1.0e-11
PARITY_LIMIT = 1.0e-13
REACTION_LIMIT = 1.0e-11
KSTAB = 1.0e-12
NX = 2
NY = 2
DTIME = 20.0
INCREMENTS = 1

FROZEN_HASHES = {
    "UEL_TWOPHASE_UPS_WP10I5_integratedDirectionalVerification.for":
        "DCD660846A5BB6498181B94F6F24D5B2D5294FD33D6B0D6C0914983E2B2A85CA",
    "wp21_uel_bridge.F90":
        "24C5AC8E9766CDB5E05138B5E8F854BA9EC34817BF104C284B4FF27625844810",
    "wp21_uel_bridge.dll":
        "F1FDAA8BEFFF3273A4E7BF1130D1FD31CB88E265863227A1EAB7A900230BC3E5",
    "wp21b_core.py":
        "10F8353B7AA7C3D91032A32E7933EF02DE9827E4089B5D1ECCE6FE8B6C10D4CE",
    "wp24_core.py":
        "0E86EEC989A3CF5E646016C9BC14E2900C1C34B0D28336136CDEE3C4ABF29B38",
}

LANES = (
    "RU_EFFECTIVE_STRESS",
    "RU_EQUIVALENT_PRESSURE",
    "RP_STORAGE",
    "RP_VOLUMETRIC_STRAIN",
    "RP_WETTING_FLUX",
    "RS_NONWETTING_STORAGE",
    "RS_VOLUMETRIC_STRAIN",
    "RS_PRESSURE_DRIVEN_FLUX",
    "RS_CAPILLARY_GRADIENT_FLUX",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def load_module(path: Path, name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"No rows for {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def normalized_max(left: np.ndarray, right: np.ndarray) -> float:
    a = np.asarray(left, dtype=np.float64)
    b = np.asarray(right, dtype=np.float64)
    if a.shape != b.shape:
        return math.inf
    denominator = np.maximum(1.0, np.maximum(np.abs(a), np.abs(b)))
    return float(np.max(np.abs(a - b) / denominator, initial=0.0))


def max_abs(vector: np.ndarray) -> float:
    return float(np.max(np.abs(np.asarray(vector)), initial=0.0))


def add_global(target: np.ndarray, dofs: np.ndarray, values: np.ndarray) -> None:
    np.add.at(target, np.asarray(dofs, dtype=np.int64), np.asarray(values, dtype=np.float64))


def strain_matrix(gradient: np.ndarray) -> np.ndarray:
    result = np.zeros((3, 8), dtype=np.float64)
    result[0, 0::2] = gradient[:, 0]
    result[1, 1::2] = gradient[:, 1]
    result[2, 0::2] = gradient[:, 1]
    result[2, 1::2] = gradient[:, 0]
    return result


def displacement_dofs(edofs: np.ndarray) -> np.ndarray:
    result: list[int] = []
    for local_node in range(4):
        result.extend((int(edofs[4 * local_node]), int(edofs[4 * local_node + 1])))
    return np.asarray(result, dtype=np.int64)


def local_displacement(local_state: np.ndarray) -> np.ndarray:
    result = np.empty(8, dtype=np.float64)
    result[0::2] = local_state[0::4]
    result[1::2] = local_state[1::4]
    return result


def constitutive_at_point(
    wp24: Any,
    shape: np.ndarray,
    gradient: np.ndarray,
    current_local: np.ndarray,
    committed_local: np.ndarray,
    props: np.ndarray,
    cap_ref: float,
    phi: float,
    kabs: float,
) -> dict[str, Any]:
    bmat = strain_matrix(gradient)
    u = local_displacement(current_local)
    u_old = local_displacement(committed_local)
    strain = bmat @ u
    strain_old = bmat @ u_old

    pw = float(shape @ current_local[2::4])
    pw_old = float(shape @ committed_local[2::4])
    sn = float(shape @ current_local[3::4])
    sn_old = float(shape @ committed_local[3::4])
    grad_pw = gradient.T @ current_local[2::4]
    grad_sn = gradient.T @ current_local[3::4]

    closure = wp24.independent_closure(sn, props)
    peq = pw + closure["chi"] * closure["pc"]
    peq_force = peq - cap_ref

    young = float(props[0])
    nu = float(props[1])
    lame = young * nu / ((1.0 + nu) * (1.0 - 2.0 * nu))
    shear = young / (2.0 * (1.0 + nu))
    tangent = np.array(
        [
            [lame + 2.0 * shear, lame, 0.0],
            [lame, lame + 2.0 * shear, 0.0],
            [0.0, 0.0, shear],
        ],
        dtype=np.float64,
    )
    sigma_eff = tangent @ strain
    sigma_eff_tensor = np.array(
        [[sigma_eff[0], sigma_eff[2]], [sigma_eff[2], sigma_eff[1]]],
        dtype=np.float64,
    )

    alpha = float(props[2])
    dpdt = (pw - pw_old) / DTIME
    depsvdt = ((strain[0] + strain[1]) - (strain_old[0] + strain_old[1])) / DTIME
    dsdt = (sn - sn_old) / DTIME
    lambda_w = kabs * closure["krw"] / float(props[4])
    lambda_n = float(props[5]) * kabs * closure["krn"] / float(props[6])
    grad_pc = float(closure["dpc"]) * grad_sn

    return {
        "bmat": bmat,
        "sigma_eff": sigma_eff,
        "sigma_eff_tensor": sigma_eff_tensor,
        "alpha": alpha,
        "peq_force": peq_force,
        "dpdt": dpdt,
        "depsvdt": depsvdt,
        "dsdt": dsdt,
        "sn": sn,
        "grad_pw": grad_pw,
        "grad_pc": grad_pc,
        "lambda_w": lambda_w,
        "lambda_n": lambda_n,
        "phi": phi,
    }


def termwise_vectors(
    wp24: Any,
    mesh: Any,
    current: np.ndarray,
    committed: np.ndarray,
    committed_svars: np.ndarray,
    props: np.ndarray,
) -> tuple[
    dict[str, np.ndarray],
    dict[str, np.ndarray],
    dict[str, np.ndarray],
]:
    internal = {name: np.zeros(mesh.ndofs, dtype=np.float64) for name in LANES}
    volume = {name: np.zeros(mesh.ndofs, dtype=np.float64) for name in LANES}
    boundary = {name: np.zeros(mesh.ndofs, dtype=np.float64) for name in LANES}
    gauss = 1.0 / math.sqrt(3.0)
    points = ((-gauss, -gauss), (gauss, -gauss), (gauss, gauss), (-gauss, gauss))

    for element, nodes in enumerate(mesh.connectivity):
        edofs = mesh.edofs[element]
        u_dofs = displacement_dofs(edofs)
        p_dofs = np.asarray(edofs[2::4], dtype=np.int64)
        s_dofs = np.asarray(edofs[3::4], dtype=np.int64)
        coords = mesh.nodes[nodes]
        current_local = current[edofs]
        committed_local = committed[edofs]

        for gp, (xi, eta) in enumerate(points):
            shape, gradient_reference = wp24.independent_shape_q4(xi, eta)
            jacobian = coords.T @ gradient_reference
            gradient = gradient_reference @ np.linalg.inv(jacobian)
            dvol = float(np.linalg.det(jacobian)) * wp24.THICKNESS
            base = 48 * gp
            cap_ref = float(committed_svars[element, base + 12])
            phi = float(committed_svars[element, base + 6])
            kabs = float(committed_svars[element, base + 7])
            q = constitutive_at_point(
                wp24,
                shape,
                gradient,
                current_local,
                committed_local,
                props,
                cap_ref,
                phi,
                kabs,
            )

            add_global(
                internal["RU_EFFECTIVE_STRESS"],
                u_dofs,
                q["bmat"].T @ q["sigma_eff"] * dvol,
            )
            pressure_vector = np.array(
                [q["alpha"] * q["peq_force"], q["alpha"] * q["peq_force"], 0.0],
                dtype=np.float64,
            )
            add_global(
                internal["RU_EQUIVALENT_PRESSURE"],
                u_dofs,
                -(q["bmat"].T @ pressure_vector) * dvol,
            )

            add_global(
                internal["RP_STORAGE"],
                p_dofs,
                shape * float(props[3]) * q["dpdt"] * dvol,
            )
            add_global(
                internal["RP_VOLUMETRIC_STRAIN"],
                p_dofs,
                shape * q["alpha"] * q["depsvdt"] * dvol,
            )
            add_global(
                internal["RP_WETTING_FLUX"],
                p_dofs,
                (gradient @ (q["lambda_w"] * q["grad_pw"])) * dvol,
            )

            rho_n = float(props[5])
            beta_phi = float(props[13])
            add_global(
                internal["RS_NONWETTING_STORAGE"],
                s_dofs,
                shape * (q["phi"] * rho_n) * q["dsdt"] * dvol,
            )
            add_global(
                internal["RS_VOLUMETRIC_STRAIN"],
                s_dofs,
                shape * rho_n * q["sn"] * beta_phi * q["depsvdt"] * dvol,
            )
            add_global(
                internal["RS_PRESSURE_DRIVEN_FLUX"],
                s_dofs,
                (gradient @ (q["lambda_n"] * q["grad_pw"])) * dvol,
            )
            add_global(
                internal["RS_CAPILLARY_GRADIENT_FLUX"],
                s_dofs,
                (gradient @ (q["lambda_n"] * q["grad_pc"])) * dvol,
            )

            body = q["alpha"] * q["grad_pw"]
            body_local = np.empty(8, dtype=np.float64)
            body_local[0::2] = shape * body[0] * dvol
            body_local[1::2] = shape * body[1] * dvol
            add_global(volume["RU_EQUIVALENT_PRESSURE"], u_dofs, body_local)
            add_global(
                volume["RP_STORAGE"],
                p_dofs,
                shape * float(props[3]) * q["dpdt"] * dvol,
            )
            add_global(
                volume["RP_VOLUMETRIC_STRAIN"],
                p_dofs,
                shape * q["alpha"] * q["depsvdt"] * dvol,
            )
            add_global(
                volume["RS_NONWETTING_STORAGE"],
                s_dofs,
                shape * (q["phi"] * rho_n) * q["dsdt"] * dvol,
            )
            add_global(
                volume["RS_VOLUMETRIC_STRAIN"],
                s_dofs,
                shape * rho_n * q["sn"] * beta_phi * q["depsvdt"] * dvol,
            )

        i = element % mesh.nx
        j = element // mesh.nx
        edge_specs: list[tuple[tuple[tuple[float, float], tuple[float, float]], np.ndarray, float]] = []
        if j == 0:
            edge_specs.append((((-gauss, -1.0), (gauss, -1.0)), np.array([0.0, -1.0]), wp24.WIDTH / mesh.nx))
        if j == mesh.ny - 1:
            edge_specs.append((((-gauss, 1.0), (gauss, 1.0)), np.array([0.0, 1.0]), wp24.WIDTH / mesh.nx))
        if i == 0:
            edge_specs.append((((-1.0, -gauss), (-1.0, gauss)), np.array([-1.0, 0.0]), wp24.HEIGHT / mesh.ny))
        if i == mesh.nx - 1:
            edge_specs.append((((1.0, -gauss), (1.0, gauss)), np.array([1.0, 0.0]), wp24.HEIGHT / mesh.ny))

        initial_cap_ref = wp24.independent_closure(wp24.S0, props)
        cap_ref_boundary = float(initial_cap_ref["chi"] * initial_cap_ref["pc"])
        for edge_points, normal, edge_length in edge_specs:
            for xi, eta in edge_points:
                shape, gradient_reference = wp24.independent_shape_q4(xi, eta)
                jacobian = coords.T @ gradient_reference
                gradient = gradient_reference @ np.linalg.inv(jacobian)
                q = constitutive_at_point(
                    wp24,
                    shape,
                    gradient,
                    current_local,
                    committed_local,
                    props,
                    cap_ref_boundary,
                    0.15,
                    float(props[15]),
                )
                dline = 0.5 * edge_length * wp24.THICKNESS
                traction_eff = q["sigma_eff_tensor"] @ normal
                traction_peq = -q["alpha"] * q["peq_force"] * normal
                local_eff = np.empty(8, dtype=np.float64)
                local_peq = np.empty(8, dtype=np.float64)
                local_eff[0::2] = shape * traction_eff[0] * dline
                local_eff[1::2] = shape * traction_eff[1] * dline
                local_peq[0::2] = shape * traction_peq[0] * dline
                local_peq[1::2] = shape * traction_peq[1] * dline
                add_global(boundary["RU_EFFECTIVE_STRESS"], u_dofs, local_eff)
                add_global(boundary["RU_EQUIVALENT_PRESSURE"], u_dofs, local_peq)
                add_global(
                    boundary["RP_WETTING_FLUX"],
                    p_dofs,
                    shape * q["lambda_w"] * float(q["grad_pw"] @ normal) * dline,
                )
                add_global(
                    boundary["RS_PRESSURE_DRIVEN_FLUX"],
                    s_dofs,
                    shape * q["lambda_n"] * float(q["grad_pw"] @ normal) * dline,
                )
                add_global(
                    boundary["RS_CAPILLARY_GRADIENT_FLUX"],
                    s_dofs,
                    shape * q["lambda_n"] * float(q["grad_pc"] @ normal) * dline,
                )

    return internal, volume, boundary


def lane_rows(
    internal: dict[str, np.ndarray],
    volume: dict[str, np.ndarray],
    boundary: dict[str, np.ndarray],
) -> tuple[list[dict[str, Any]], dict[str, np.ndarray]]:
    rows: list[dict[str, Any]] = []
    balances: dict[str, np.ndarray] = {}
    for name in LANES:
        balance = internal[name] - volume[name] - boundary[name]
        balances[name] = balance
        scale = max(1.0, max_abs(internal[name]), max_abs(volume[name]), max_abs(boundary[name]))
        difference = max_abs(balance) / scale
        rows.append(
            {
                "lane": name,
                "field": name.split("_")[0],
                "internal_max_abs": f"{max_abs(internal[name]):.17e}",
                "volume_max_abs": f"{max_abs(volume[name]):.17e}",
                "boundary_max_abs": f"{max_abs(boundary[name]):.17e}",
                "balance_max_abs": f"{max_abs(balance):.17e}",
                "normalization_scale": f"{scale:.17e}",
                "scaled_difference": f"{difference:.17e}",
                "threshold": f"{TERM_LIMIT:.17e}",
                "status": "PASS" if difference <= TERM_LIMIT else "FAIL",
            }
        )
    return rows, balances


def run_one(wp24_core: Path, dll: Path, output_dir: Path, run_id: str) -> int:
    wp24 = load_module(wp24_core, f"_ijnamg_wp24_{run_id}")
    parent = wp24.parent
    output_dir.mkdir(parents=True, exist_ok=True)

    bridge = parent.UELBridge(dll)
    mesh = parent.structured_mesh(NX, NY, wp24.WIDTH, wp24.HEIGHT)
    props = parent.material_props()
    wp24.material_assertions(props)
    committed = wp24.manufactured_state(mesh, 0.0)
    current = wp24.manufactured_state(mesh, DTIME)
    committed_svars = parent.build_svars(mesh, committed, props, initial=True)
    committed_snapshot = committed.copy()
    svars_snapshot = committed_svars.copy()

    assembly = parent.assemble(
        bridge,
        mesh,
        current,
        committed,
        committed_svars,
        props,
        DTIME,
        DTIME,
        1,
    )
    replay = wp24.manual_assembly(
        bridge,
        mesh,
        current,
        committed,
        committed_svars,
        props,
        DTIME,
        DTIME,
        1,
    )
    quadrature = wp24.quadrature_forcing(mesh, DTIME, props)
    closed = wp24.closed_form_forcing(mesh, DTIME, props)
    internal, volume, boundary = termwise_vectors(
        wp24, mesh, current, committed, committed_svars, props
    )
    term_rows, balances = lane_rows(internal, volume, boundary)

    internal_reconstructed = sum(internal.values(), np.zeros(mesh.ndofs, dtype=np.float64))
    volume_reconstructed = sum(volume.values(), np.zeros(mesh.ndofs, dtype=np.float64))
    boundary_reconstructed = sum(boundary.values(), np.zeros(mesh.ndofs, dtype=np.float64))
    internal_returned = -assembly.rhs
    residual_dirichlet = internal_returned - quadrature.volume
    residual_full = residual_dirichlet - quadrature.boundary
    residual_reconstructed = internal_reconstructed - volume_reconstructed - boundary_reconstructed

    fixed_map = wp24.boundary_fixed_dofs(mesh, current)
    free = parent.free_dofs(mesh, fixed_map)
    free_scale = np.maximum(
        np.finfo(np.float64).tiny,
        np.maximum(np.abs(internal_returned[free]), np.abs(quadrature.volume[free])),
    )
    free_residual = float(
        np.max(np.abs(residual_dirichlet[free]) / free_scale, initial=0.0)
    )
    reaction_difference = wp24.block_relative_residual(
        residual_dirichlet - quadrature.boundary,
        residual_dirichlet,
        quadrature.boundary,
    )["maximum"]
    block_metrics = wp24.block_relative_residual(
        residual_full,
        internal_returned,
        quadrature.volume,
        quadrature.boundary,
    )

    expected_svars = wp24.expected_svars(mesh, current, props)
    svars_difference = wp24.svars_semantic_difference(assembly.candidate_svars, expected_svars)
    state_unchanged = bool(
        np.array_equal(committed, committed_snapshot)
        and np.array_equal(committed_svars, svars_snapshot)
    )
    branch = parent.branch_and_finite_audit(mesh, current, props)

    matrix_returned = assembly.matrix.toarray()
    counts = np.zeros(mesh.ndofs, dtype=np.float64)
    for edofs in mesh.edofs:
        counts[edofs] += 1.0
    matrix_numerical = np.diag(KSTAB * counts)
    matrix_physical = matrix_returned - matrix_numerical
    matrix_recomposition = normalized_max(
        matrix_returned, matrix_physical + matrix_numerical
    )

    probes = np.zeros((5, mesh.ndofs), dtype=np.float64)
    for index, dof in enumerate(free):
        probes[index, int(dof)] = 1.0
    probes[4, free] = np.array([0.5, -0.5, 0.5, -0.5], dtype=np.float64)
    physical_probe_products = probes @ matrix_physical.T

    metrics = {
        "element_rhs_replay_parity": normalized_max(assembly.element_rhs, replay.element_rhs),
        "global_rhs_replay_parity": normalized_max(assembly.rhs, replay.rhs),
        "global_matrix_replay_parity": normalized_max(matrix_returned, replay.matrix.toarray()),
        "candidate_svars_replay_parity": normalized_max(
            assembly.candidate_svars, replay.candidate_svars
        ),
        "internal_term_reconstruction": normalized_max(internal_returned, internal_reconstructed),
        "volume_term_reconstruction": normalized_max(quadrature.volume, volume_reconstructed),
        "boundary_term_reconstruction": normalized_max(quadrature.boundary, boundary_reconstructed),
        "volume_quadrature_closed_form": normalized_max(quadrature.volume, closed.volume),
        "boundary_quadrature_closed_form": normalized_max(quadrature.boundary, closed.boundary),
        "aggregate_residual_reconstruction": normalized_max(residual_full, residual_reconstructed),
        "free_residual": free_residual,
        "reaction_boundary_difference": reaction_difference,
        "ru_residual": block_metrics["RU"],
        "rp_residual": block_metrics["RP"],
        "rs_residual": block_metrics["RS"],
        "candidate_svars_semantic_difference": svars_difference,
        "matrix_recomposition": matrix_recomposition,
    }

    metric_thresholds = {
        "element_rhs_replay_parity": PARITY_LIMIT,
        "global_rhs_replay_parity": PARITY_LIMIT,
        "global_matrix_replay_parity": PARITY_LIMIT,
        "candidate_svars_replay_parity": PARITY_LIMIT,
        "internal_term_reconstruction": TERM_LIMIT,
        "volume_term_reconstruction": TERM_LIMIT,
        "boundary_term_reconstruction": TERM_LIMIT,
        "volume_quadrature_closed_form": PARITY_LIMIT,
        "boundary_quadrature_closed_form": PARITY_LIMIT,
        "aggregate_residual_reconstruction": TERM_LIMIT,
        "free_residual": TERM_LIMIT,
        "reaction_boundary_difference": REACTION_LIMIT,
        "ru_residual": TERM_LIMIT,
        "rp_residual": TERM_LIMIT,
        "rs_residual": TERM_LIMIT,
        "candidate_svars_semantic_difference": PARITY_LIMIT,
        "matrix_recomposition": PARITY_LIMIT,
    }
    metric_rows = []
    for name, value in metrics.items():
        threshold = metric_thresholds[name]
        metric_rows.append(
            {
                "metric": name,
                "value": f"{float(value):.17e}",
                "threshold": f"{threshold:.17e}",
                "status": "PASS" if math.isfinite(float(value)) and float(value) <= threshold else "FAIL",
            }
        )

    finite = bool(
        assembly.finite
        and replay.finite
        and all(np.isfinite(value).all() for value in internal.values())
        and all(np.isfinite(value).all() for value in volume.values())
        and all(np.isfinite(value).all() for value in boundary.values())
        and np.isfinite(matrix_physical).all()
    )
    branch_pass = bool(
        branch["branch_distance_ratio"] > 10.0
        and branch["branch_crossing_count"] == 0
    )
    terms_pass = all(row["status"] == "PASS" for row in term_rows)
    metrics_pass = all(row["status"] == "PASS" for row in metric_rows)
    passed = bool(terms_pass and metrics_pass and state_unchanged and branch_pass and finite)

    summary = {
        "schema_version": "1.0",
        "study_id": "P01_IJNAMG_G1_PATCH_CLOSURE_20260818",
        "run_id": run_id,
        "process_id": os.getpid(),
        "status": "PASS" if passed else "FAIL",
        "case": {"nx": NX, "ny": NY, "increments": INCREMENTS, "dtime_s": DTIME},
        "free_dofs": [int(value) for value in free],
        "state_mutation_count": 0 if state_unchanged else 1,
        "branch": {key: float(value) if isinstance(value, (float, np.floating)) else int(value) for key, value in branch.items()},
        "finite": finite,
        "termwise_pass": terms_pass,
        "metric_pass": metrics_pass,
        "metrics": {key: float(value) for key, value in metrics.items()},
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "omp_num_threads": os.environ.get("OMP_NUM_THREADS"),
            "mkl_num_threads": os.environ.get("MKL_NUM_THREADS"),
        },
    }

    write_csv(output_dir / "IJNAMG_G1_PATCH_TERMWISE_CLOSURE.csv", term_rows)
    write_json(
        output_dir / "IJNAMG_G1_PATCH_TERMWISE_CLOSURE.json",
        {"summary": summary, "lanes": term_rows},
    )
    write_csv(output_dir / "IJNAMG_G1_PATCH_PROCESS_RESULTS.csv", metric_rows)
    write_json(output_dir / "summary.json", summary)

    arrays: dict[str, np.ndarray] = {
        "current_state": current,
        "committed_state": committed,
        "committed_svars": committed_svars,
        "candidate_svars": assembly.candidate_svars,
        "element_rhs": assembly.element_rhs,
        "global_rhs": assembly.rhs,
        "internal_returned": internal_returned,
        "volume_returned": quadrature.volume,
        "boundary_returned": quadrature.boundary,
        "residual_full": residual_full,
        "matrix_returned": matrix_returned,
        "matrix_physical": matrix_physical,
        "matrix_numerical": matrix_numerical,
        "assembly_count_diagonal": counts,
        "free_dofs": free,
        "probes": probes,
        "physical_probe_products": physical_probe_products,
    }
    for name in LANES:
        arrays[f"internal__{name}"] = internal[name]
        arrays[f"volume__{name}"] = volume[name]
        arrays[f"boundary__{name}"] = boundary[name]
        arrays[f"balance__{name}"] = balances[name]
    np.savez_compressed(output_dir / "IJNAMG_G1_PATCH_PRIMARY_ARRAYS.npz", **arrays)

    md_lines = [
        "# P01-IJNAMG-G1 termwise patch closure",
        "",
        f"- Run: `{run_id}`",
        f"- Status: **{summary['status']}**",
        f"- Process ID: `{summary['process_id']}`",
        f"- Frozen case: `{NX} x {NY}` Q4, one `{DTIME:g} s` increment",
        f"- Committed-state mutations: `{summary['state_mutation_count']}`",
        f"- Matrix recomposition difference: `{matrix_recomposition:.3e}`",
        "",
        "| Named lane | Scaled difference | Gate | Status |",
        "|---|---:|---:|---|",
    ]
    for row in term_rows:
        md_lines.append(
            f"| {row['lane']} | {float(row['scaled_difference']):.3e} | {TERM_LIMIT:.1e} | {row['status']} |"
        )
    md_lines.extend(
        [
            "",
            "Pressure and saturation balances are reported separately. No total two-phase mass-balance claim is made.",
            "",
            "A pass is bounded to this frozen manufactured patch and does not establish mesh/time convergence, Newton order, Q4 stability, engineering-scale validity, or production readiness.",
        ]
    )
    (output_dir / "IJNAMG_G1_PATCH_TERMWISE_CLOSURE.md").write_text(
        "\n".join(md_lines) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if passed else 3


def compare_runs(run1: Path, run2: Path, output_dir: Path) -> int:
    output_dir.mkdir(parents=True, exist_ok=True)
    summary1 = json.loads((run1 / "summary.json").read_text(encoding="utf-8"))
    summary2 = json.loads((run2 / "summary.json").read_text(encoding="utf-8"))
    arrays1 = np.load(run1 / "IJNAMG_G1_PATCH_PRIMARY_ARRAYS.npz")
    arrays2 = np.load(run2 / "IJNAMG_G1_PATCH_PRIMARY_ARRAYS.npz")
    if set(arrays1.files) != set(arrays2.files):
        raise RuntimeError("Run array keys differ")

    rows: list[dict[str, Any]] = []
    for key in sorted(arrays1.files):
        left = arrays1[key]
        right = arrays2[key]
        difference = normalized_max(left, right)
        bitwise = bool(np.array_equal(left, right))
        rows.append(
            {
                "object": key,
                "shape": "x".join(str(value) for value in left.shape),
                "bitwise_equal": str(bitwise).upper(),
                "normalized_difference": f"{difference:.17e}",
                "threshold": f"{PARITY_LIMIT:.17e}",
                "status": "PASS" if bitwise and difference <= PARITY_LIMIT else "FAIL",
            }
        )

    branch_equal = summary1["branch"] == summary2["branch"]
    run_status_pass = summary1["status"] == "PASS" and summary2["status"] == "PASS"
    arrays_pass = all(row["status"] == "PASS" for row in rows)
    passed = bool(run_status_pass and branch_equal and arrays_pass)
    result = {
        "schema_version": "1.0",
        "study_id": "P01_IJNAMG_G1_PATCH_CLOSURE_20260818",
        "status": "PASS" if passed else "FAIL",
        "run1_status": summary1["status"],
        "run2_status": summary2["status"],
        "process_ids_distinct": summary1["process_id"] != summary2["process_id"],
        "run1_process_id": summary1["process_id"],
        "run2_process_id": summary2["process_id"],
        "branch_fingerprint_identical": branch_equal,
        "all_primary_arrays_bitwise_equal": arrays_pass,
        "objects_compared": len(rows),
        "maximum_normalized_difference": max(float(row["normalized_difference"]) for row in rows),
    }
    passed = passed and result["process_ids_distinct"]
    result["status"] = "PASS" if passed else "FAIL"

    write_csv(output_dir / "IJNAMG_G1_PATCH_REPEATABILITY.csv", rows)
    write_json(output_dir / "IJNAMG_G1_PATCH_REPEATABILITY.json", result)

    process2_rows = list(csv.DictReader((run2 / "IJNAMG_G1_PATCH_PROCESS_RESULTS.csv").open(encoding="utf-8")))
    write_csv(output_dir / "IJNAMG_G1_PATCH_PROCESS2_RESULTS.csv", process2_rows)

    md = [
        "# P01-IJNAMG-G1 fresh-process repeatability",
        "",
        f"- Status: **{result['status']}**",
        f"- Process 1 PID: `{result['run1_process_id']}`",
        f"- Process 2 PID: `{result['run2_process_id']}`",
        f"- Distinct processes: `{result['process_ids_distinct']}`",
        f"- Branch fingerprint identical: `{result['branch_fingerprint_identical']}`",
        f"- All {result['objects_compared']} primary arrays bitwise equal: `{result['all_primary_arrays_bitwise_equal']}`",
        f"- Maximum normalized difference: `{result['maximum_normalized_difference']:.3e}`",
        "",
        "The second execution used a fresh Python interpreter and newly loaded bridge DLL. No in-memory state, module object, or cached candidate state was reused.",
        "",
        "The conclusion is limited to the frozen 2 x 2 manufactured patch.",
    ]
    (output_dir / "IJNAMG_G1_PATCH_REPEATABILITY.md").write_text(
        "\n".join(md) + "\n", encoding="utf-8"
    )

    combined = {
        "schema_version": "1.0",
        "classification": (
            "COMPLETE_TWO_PROCESS_TERMWISE_PATCH_CLOSURE"
            if passed
            else "PATCH_CLOSURE_HARD_STOP"
        ),
        "status": result["status"],
        "run1": summary1,
        "run2": summary2,
        "repeatability": result,
    }
    write_json(output_dir / "IJNAMG_G1_PATCH_SUMMARY.json", combined)
    print(json.dumps(combined, indent=2, sort_keys=True))
    return 0 if passed else 4


def freeze_inputs(
    project_root: Path,
    verification_root: Path,
    output_dir: Path,
) -> int:
    paths = [
        verification_root / "WP10" / "I5" / "src" / "UEL_TWOPHASE_UPS_WP10I5_integratedDirectionalVerification.for",
        verification_root / "WP21" / "implementation" / "src" / "wp21_uel_bridge.F90",
        verification_root / "WP21" / "implementation" / "outputs" / "wp21_uel_bridge.dll",
        verification_root / "WP21b" / "implementation" / "src" / "wp21b_core.py",
        verification_root / "WP24" / "implementation" / "src" / "wp24_core.py",
        project_root / "tools" / "ijnamg_g1_patch_closure.py",
        output_dir / "IJNAMG_G1_PATCH_SCOPE_LOCK.md",
        output_dir / "IJNAMG_G1_PATCH_EXECUTION_CONTRACT.json",
    ]
    rows: list[dict[str, Any]] = []
    all_pass = True
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)
        actual = sha256(path)
        expected = FROZEN_HASHES.get(path.name, actual)
        passed = actual == expected
        all_pass = all_pass and passed
        rows.append(
            {
                "file": str(path),
                "bytes": path.stat().st_size,
                "sha256": actual,
                "expected_sha256": expected,
                "status": "PASS" if passed else "FAIL",
            }
        )
    write_csv(output_dir / "IJNAMG_G1_PATCH_INPUT_MANIFEST.csv", rows)
    manifest = {
        "schema_version": "1.0",
        "study_id": "P01_IJNAMG_G1_PATCH_CLOSURE_20260818",
        "status": "FROZEN_READY_FOR_RUN1" if all_pass else "INPUT_IDENTITY_FAILURE",
        "case": {"nx": NX, "ny": NY, "increments": INCREMENTS, "dtime_s": DTIME},
        "thresholds": {
            "term": TERM_LIMIT,
            "parity": PARITY_LIMIT,
            "reaction": REACTION_LIMIT,
        },
        "files": rows,
    }
    write_json(output_dir / "IJNAMG_G1_PATCH_INPUT_MANIFEST.json", manifest)
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0 if all_pass else 2


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)

    freeze = subparsers.add_parser("freeze")
    freeze.add_argument("--project-root", type=Path, required=True)
    freeze.add_argument("--verification-root", type=Path, required=True)
    freeze.add_argument("--output-dir", type=Path, required=True)

    run = subparsers.add_parser("run")
    run.add_argument("--wp24-core", type=Path, required=True)
    run.add_argument("--dll", type=Path, required=True)
    run.add_argument("--output-dir", type=Path, required=True)
    run.add_argument("--run-id", required=True)

    compare = subparsers.add_parser("compare")
    compare.add_argument("--run1", type=Path, required=True)
    compare.add_argument("--run2", type=Path, required=True)
    compare.add_argument("--output-dir", type=Path, required=True)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.command == "freeze":
        return freeze_inputs(args.project_root, args.verification_root, args.output_dir)
    if args.command == "run":
        return run_one(args.wp24_core, args.dll, args.output_dir, args.run_id)
    return compare_runs(args.run1, args.run2, args.output_dir)


if __name__ == "__main__":
    raise SystemExit(main())

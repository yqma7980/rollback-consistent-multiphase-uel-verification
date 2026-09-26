from __future__ import annotations

import importlib.util
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla


HERE = Path(__file__).resolve()
PARENT_CORE = (
    HERE.parents[3] / "WP21b" / "implementation" / "src" / "wp21b_core.py"
)
SPEC = importlib.util.spec_from_file_location("_wp21b_immutable_core_for_wp24", PARENT_CORE)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Cannot load immutable WP21b core: {PARENT_CORE}")
parent = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = parent
SPEC.loader.exec_module(parent)


WIDTH = 0.025
HEIGHT = 0.1
THICKNESS = 1.0
FINAL_TIME = 20.0
P0 = 12.0e6
P1 = -1.0e5
GAMMA = 0.2
S0 = 0.25
S1 = 0.005
U0 = 5.0e-7
KSTAB = 1.0e-12

RESIDUAL_LIMIT = 1.0e-11
PARITY_LIMIT = 1.0e-13
REACTION_LIMIT = 1.0e-11
SVARS_LIMIT = 1.0e-13
GUARD_LIMIT = 1.0e-8
CORRECTION_LIMIT = 1.0e-8


def normalize_tool_status(raw: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    passed = bool(raw["status"])
    result = {**raw, "schema_version": "1.0", "status": "PASS" if passed else "FAIL"}
    return result, passed


def normalized_max(a: np.ndarray, b: np.ndarray) -> float:
    left = np.asarray(a, dtype=np.float64)
    right = np.asarray(b, dtype=np.float64)
    if left.shape != right.shape:
        return math.inf
    denominator = np.maximum(1.0, np.maximum(np.abs(left), np.abs(right)))
    return float(np.max(np.abs(left - right) / denominator, initial=0.0))


def relative_vector_difference(a: np.ndarray, b: np.ndarray) -> float:
    left = np.asarray(a, dtype=np.float64)
    right = np.asarray(b, dtype=np.float64)
    numerator = float(np.linalg.norm(left - right))
    denominator = max(
        float(np.linalg.norm(left)),
        float(np.linalg.norm(right)),
        np.finfo(np.float64).tiny,
    )
    return numerator / denominator


def independent_shape_q4(xi: float, eta: float) -> tuple[np.ndarray, np.ndarray]:
    shape = 0.25 * np.array(
        [
            (1.0 - xi) * (1.0 - eta),
            (1.0 + xi) * (1.0 - eta),
            (1.0 + xi) * (1.0 + eta),
            (1.0 - xi) * (1.0 + eta),
        ],
        dtype=np.float64,
    )
    gradient = 0.25 * np.array(
        [
            (-(1.0 - eta), -(1.0 - xi)),
            (1.0 - eta, -(1.0 + xi)),
            (1.0 + eta, 1.0 + xi),
            (-(1.0 + eta), 1.0 - xi),
        ],
        dtype=np.float64,
    )
    return shape, gradient


def independent_closure(sn: float, props: np.ndarray) -> dict[str, float]:
    sw = 1.0 - sn
    denominator = max(1.0e-12, 1.0 - props[7] - props[8])
    se_raw = (sw - props[7]) / denominator
    se = min(1.0 - 1.0e-6, max(1.0e-6, se_raw))
    dse = -1.0 / denominator if 1.0e-6 < se_raw < 1.0 - 1.0e-6 else 0.0
    pc = props[9] * (se ** (-1.0 / props[10]) - 1.0)
    dpc = -(props[9] / props[10]) * se ** (-1.0 / props[10] - 1.0) * dse
    return {
        "sw": sw,
        "se_raw": se_raw,
        "se": se,
        "pc": pc,
        "dpc": dpc,
        "krw": se ** props[11],
        "krn": (1.0 - se) ** props[12],
        "chi": 1.0 - se,
        "branch_distance": min(se_raw - 1.0e-6, 1.0 - 1.0e-6 - se_raw),
    }


def manufactured_state(mesh: Any, time_s: float) -> np.ndarray:
    tau = time_s / FINAL_TIME
    y_bar = mesh.nodes[:, 1] / HEIGHT
    state = np.zeros(mesh.ndofs, dtype=np.float64)
    state[1::4] = U0 * tau * y_bar
    state[2::4] = P0 + P1 * tau * (1.0 + GAMMA * y_bar)
    state[3::4] = S0 + S1 * tau
    return state


def material_assertions(props: np.ndarray) -> None:
    expected = parent.material_props()
    if not np.array_equal(props, expected):
        raise RuntimeError("Frozen material properties changed")
    if props[17] != 0.0 or props[19] != 0.0:
        raise RuntimeError("Manufactured patch requires frozen zero permeability sensitivities")
    if not (props[20] < props[15] < props[21]):
        raise RuntimeError("Reference permeability is not inside frozen bounds")


def exact_quantities(x: float, y: float, time_s: float, props: np.ndarray) -> dict[str, Any]:
    del x
    tau = time_s / FINAL_TIME
    sn = S0 + S1 * tau
    closure = independent_closure(sn, props)
    initial = independent_closure(S0, props)
    pw = P0 + P1 * tau * (1.0 + GAMMA * y / HEIGHT)
    cap_ref = initial["chi"] * initial["pc"]
    peq = pw + closure["chi"] * closure["pc"]
    pm = peq - cap_ref
    dpw_dy = P1 * tau * GAMMA / HEIGHT
    dpw_dt = P1 * (1.0 + GAMMA * y / HEIGHT) / FINAL_TIME
    dsn_dt = S1 / FINAL_TIME
    epsv = U0 * tau / HEIGHT
    depsv_dt = U0 / (FINAL_TIME * HEIGHT)

    young, nu, alpha = props[0], props[1], props[2]
    lame = young * nu / ((1.0 + nu) * (1.0 - 2.0 * nu))
    shear = young / (2.0 * (1.0 + nu))
    sigma_eff = np.array(
        [lame * epsv, (lame + 2.0 * shear) * epsv, 0.0], dtype=np.float64
    )
    sigma_total = np.array(
        [[sigma_eff[0] - alpha * pm, 0.0], [0.0, sigma_eff[1] - alpha * pm]],
        dtype=np.float64,
    )
    body = np.array([0.0, alpha * dpw_dy], dtype=np.float64)

    kabs = props[15]
    lambda_w = kabs * closure["krw"] / props[4]
    lambda_n = props[5] * kabs * closure["krn"] / props[6]
    q_p = props[3] * dpw_dt + alpha * depsv_dt
    q_s = (
        props[5] * 0.15 * dsn_dt
        + props[5] * sn * props[13] * depsv_dt
    )
    return {
        "pw": pw,
        "sn": sn,
        "closure": closure,
        "cap_ref": cap_ref,
        "peq": peq,
        "pm": pm,
        "epsv": epsv,
        "sigma_eff": sigma_eff,
        "sigma_total": sigma_total,
        "body": body,
        "grad_pw": np.array([0.0, dpw_dy], dtype=np.float64),
        "q_p": q_p,
        "q_s": q_s,
        "lambda_w": lambda_w,
        "lambda_n": lambda_n,
        "phi": 0.15,
        "kabs": kabs,
        "cf": 1.0e-9,
    }


@dataclass
class Forcing:
    volume: np.ndarray
    boundary: np.ndarray


def _add_boundary_quadrature(
    forcing: np.ndarray,
    mesh: Any,
    element: int,
    edge: str,
    time_s: float,
    props: np.ndarray,
) -> None:
    gauss = 1.0 / math.sqrt(3.0)
    nodes = mesh.connectivity[element]
    coords = mesh.nodes[nodes]
    if edge == "bottom":
        points = ((-gauss, -1.0), (gauss, -1.0))
        normal = np.array([0.0, -1.0])
        edge_jacobian = (WIDTH / mesh.nx) / 2.0
    elif edge == "top":
        points = ((-gauss, 1.0), (gauss, 1.0))
        normal = np.array([0.0, 1.0])
        edge_jacobian = (WIDTH / mesh.nx) / 2.0
    elif edge == "left":
        points = ((-1.0, -gauss), (-1.0, gauss))
        normal = np.array([-1.0, 0.0])
        edge_jacobian = (HEIGHT / mesh.ny) / 2.0
    else:
        points = ((1.0, -gauss), (1.0, gauss))
        normal = np.array([1.0, 0.0])
        edge_jacobian = (HEIGHT / mesh.ny) / 2.0

    for xi, eta in points:
        shape, _ = independent_shape_q4(xi, eta)
        xy = shape @ coords
        exact = exact_quantities(float(xy[0]), float(xy[1]), time_s, props)
        traction = exact["sigma_total"] @ normal
        weak_p = exact["lambda_w"] * float(exact["grad_pw"] @ normal)
        weak_s = exact["lambda_n"] * float(exact["grad_pw"] @ normal)
        for local, node in enumerate(nodes):
            weight = shape[local] * edge_jacobian * THICKNESS
            forcing[4 * node] += weight * traction[0]
            forcing[4 * node + 1] += weight * traction[1]
            forcing[4 * node + 2] += weight * weak_p
            forcing[4 * node + 3] += weight * weak_s


def quadrature_forcing(mesh: Any, time_s: float, props: np.ndarray) -> Forcing:
    volume = np.zeros(mesh.ndofs, dtype=np.float64)
    boundary = np.zeros(mesh.ndofs, dtype=np.float64)
    gauss = 1.0 / math.sqrt(3.0)
    points = ((-gauss, -gauss), (gauss, -gauss), (gauss, gauss), (-gauss, gauss))

    for element, nodes in enumerate(mesh.connectivity):
        coords = mesh.nodes[nodes]
        for xi, eta in points:
            shape, gradient_reference = independent_shape_q4(xi, eta)
            jacobian = coords.T @ gradient_reference
            dvol = float(np.linalg.det(jacobian)) * THICKNESS
            xy = shape @ coords
            exact = exact_quantities(float(xy[0]), float(xy[1]), time_s, props)
            for local, node in enumerate(nodes):
                weight = shape[local] * dvol
                volume[4 * node] += weight * exact["body"][0]
                volume[4 * node + 1] += weight * exact["body"][1]
                volume[4 * node + 2] += weight * exact["q_p"]
                volume[4 * node + 3] += weight * exact["q_s"]

        i = element % mesh.nx
        j = element // mesh.nx
        if j == 0:
            _add_boundary_quadrature(boundary, mesh, element, "bottom", time_s, props)
        if j == mesh.ny - 1:
            _add_boundary_quadrature(boundary, mesh, element, "top", time_s, props)
        if i == 0:
            _add_boundary_quadrature(boundary, mesh, element, "left", time_s, props)
        if i == mesh.nx - 1:
            _add_boundary_quadrature(boundary, mesh, element, "right", time_s, props)
    return Forcing(volume, boundary)


def _closed_edge(
    vector: np.ndarray,
    mesh: Any,
    node_a: int,
    node_b: int,
    normal: np.ndarray,
    length: float,
    time_s: float,
    props: np.ndarray,
) -> None:
    qa = exact_quantities(*mesh.nodes[node_a], time_s, props)
    qb = exact_quantities(*mesh.nodes[node_b], time_s, props)
    ta = qa["sigma_total"] @ normal
    tb = qb["sigma_total"] @ normal
    pa = qa["lambda_w"] * float(qa["grad_pw"] @ normal)
    pb = qb["lambda_w"] * float(qb["grad_pw"] @ normal)
    sa = qa["lambda_n"] * float(qa["grad_pw"] @ normal)
    sb = qb["lambda_n"] * float(qb["grad_pw"] @ normal)
    values_a = np.array([ta[0], ta[1], pa, sa])
    values_b = np.array([tb[0], tb[1], pb, sb])
    vector[4 * node_a : 4 * node_a + 4] += length * (2.0 * values_a + values_b) / 6.0
    vector[4 * node_b : 4 * node_b + 4] += length * (values_a + 2.0 * values_b) / 6.0


def closed_form_forcing(mesh: Any, time_s: float, props: np.ndarray) -> Forcing:
    volume = np.zeros(mesh.ndofs, dtype=np.float64)
    boundary = np.zeros(mesh.ndofs, dtype=np.float64)
    area = WIDTH * HEIGHT / mesh.nelements
    for nodes in mesh.connectivity:
        y_bottom = float(mesh.nodes[int(nodes[0]), 1])
        y_top = float(mesh.nodes[int(nodes[2]), 1])
        bottom = exact_quantities(0.0, y_bottom, time_s, props)
        top = exact_quantities(0.0, y_top, time_s, props)
        source_bottom = np.array(
            [bottom["body"][0], bottom["body"][1], bottom["q_p"], bottom["q_s"]]
        )
        source_top = np.array(
            [top["body"][0], top["body"][1], top["q_p"], top["q_s"]]
        )
        bottom_load = area * (2.0 * source_bottom + source_top) / 12.0
        top_load = area * (source_bottom + 2.0 * source_top) / 12.0
        for node in (int(nodes[0]), int(nodes[1])):
            volume[4 * node : 4 * node + 4] += bottom_load
        for node in (int(nodes[2]), int(nodes[3])):
            volume[4 * node : 4 * node + 4] += top_load

    dx = WIDTH / mesh.nx
    dy = HEIGHT / mesh.ny
    for element, nodes in enumerate(mesh.connectivity):
        i = element % mesh.nx
        j = element // mesh.nx
        if j == 0:
            _closed_edge(boundary, mesh, int(nodes[0]), int(nodes[1]), np.array([0.0, -1.0]), dx, time_s, props)
        if j == mesh.ny - 1:
            _closed_edge(boundary, mesh, int(nodes[3]), int(nodes[2]), np.array([0.0, 1.0]), dx, time_s, props)
        if i == 0:
            _closed_edge(boundary, mesh, int(nodes[0]), int(nodes[3]), np.array([-1.0, 0.0]), dy, time_s, props)
        if i == mesh.nx - 1:
            _closed_edge(boundary, mesh, int(nodes[1]), int(nodes[2]), np.array([1.0, 0.0]), dy, time_s, props)
    return Forcing(volume, boundary)


def boundary_fixed_dofs(mesh: Any, state: np.ndarray) -> dict[int, float]:
    boundary_nodes = np.unique(
        np.concatenate((mesh.top_nodes, mesh.bottom_nodes, mesh.left_nodes, mesh.right_nodes))
    )
    fixed: dict[int, float] = {}
    for node in boundary_nodes:
        for component in range(4):
            dof = 4 * int(node) + component
            fixed[dof] = float(state[dof])
    return fixed


def expected_svars(mesh: Any, state: np.ndarray, props: np.ndarray) -> np.ndarray:
    result = np.full((mesh.nelements, parent.NSVARS), np.nan, dtype=np.float64)
    gauss = 1.0 / math.sqrt(3.0)
    points = ((-gauss, -gauss), (gauss, -gauss), (gauss, gauss), (-gauss, gauss))
    for element, nodes in enumerate(mesh.connectivity):
        coords = mesh.nodes[nodes]
        element_state = state[mesh.edofs[element]]
        for gp, (xi, eta) in enumerate(points):
            shape, gradient_reference = independent_shape_q4(xi, eta)
            gradient = gradient_reference @ np.linalg.inv(coords.T @ gradient_reference)
            ux = element_state[0::4]
            uy = element_state[1::4]
            pw = float(shape @ element_state[2::4])
            sn = float(shape @ element_state[3::4])
            epsv = float(gradient[:, 0] @ ux + gradient[:, 1] @ uy)
            closure = independent_closure(sn, props)
            peq = pw + closure["chi"] * closure["pc"]
            initial = independent_closure(S0, props)
            cap_ref = initial["chi"] * initial["pc"]
            young, nu = props[0], props[1]
            lame = young * nu / ((1.0 + nu) * (1.0 - 2.0 * nu))
            shear = young / (2.0 * (1.0 + nu))
            exx = float(gradient[:, 0] @ ux)
            eyy = float(gradient[:, 1] @ uy)
            gxy = float(gradient[:, 1] @ ux + gradient[:, 0] @ uy)
            base = 48 * gp
            result[element, base : base + 14] = (
                pw,
                sn,
                closure["sw"],
                closure["pc"],
                peq,
                epsv,
                0.15,
                props[15],
                1.0e-9,
                (lame + 2.0 * shear) * exx + lame * eyy,
                lame * exx + (lame + 2.0 * shear) * eyy,
                shear * gxy,
                cap_ref,
                1.0,
            )
    return result


def svars_semantic_difference(candidate: np.ndarray, expected: np.ndarray) -> float:
    selected: list[float] = []
    reference: list[float] = []
    for gp in range(4):
        indices = [48 * gp + index for index in range(14)]
        selected.extend(candidate[:, indices].reshape(-1).tolist())
        reference.extend(expected[:, indices].reshape(-1).tolist())
    return normalized_max(np.asarray(selected), np.asarray(reference))


def manual_assembly(
    bridge: Any,
    mesh: Any,
    current: np.ndarray,
    committed: np.ndarray,
    svars: np.ndarray,
    props: np.ndarray,
    total_time: float,
    dtime: float,
    kinc: int,
) -> Any:
    rhs = np.zeros(mesh.ndofs, dtype=np.float64)
    values = np.empty(mesh.nelements * parent.NDOF_EL * parent.NDOF_EL, dtype=np.float64)
    candidate = np.empty_like(svars)
    element_rhs = np.empty((mesh.nelements, parent.NDOF_EL), dtype=np.float64)
    pnewdt_min = math.inf
    finite = True
    for element in range(mesh.nelements):
        edofs = mesh.edofs[element]
        local_rhs, local_matrix, local_svars, pnewdt = bridge.evaluate(
            mesh.nodes[mesh.connectivity[element]],
            current[edofs],
            committed[edofs],
            svars[element],
            props,
            total_time,
            dtime,
            kinc,
            element + 1,
        )
        np.add.at(rhs, edofs, local_rhs)
        start = element * parent.NDOF_EL * parent.NDOF_EL
        values[start : start + parent.NDOF_EL * parent.NDOF_EL] = local_matrix.reshape(-1)
        candidate[element] = local_svars
        element_rhs[element] = local_rhs
        pnewdt_min = min(pnewdt_min, pnewdt)
        finite = finite and bool(
            np.isfinite(local_rhs).all()
            and np.isfinite(local_matrix).all()
            and np.isfinite(local_svars).all()
        )
    rows, cols, reduced = parent.stable_key_sequential_reduce(mesh.rows, mesh.cols, values)
    matrix = sp.csc_matrix((reduced, (rows, cols)), shape=(mesh.ndofs, mesh.ndofs))
    matrix.sort_indices()
    return parent.Assembly(rhs, matrix, candidate, element_rhs, pnewdt_min, finite)


def block_indices(ndofs: int, component: int) -> np.ndarray:
    return np.arange(component, ndofs, 4, dtype=np.int64)


def block_relative_residual(residual: np.ndarray, *references: np.ndarray) -> dict[str, float]:
    labels = ("RU_X", "RU_Y", "RP", "RS")
    result: dict[str, float] = {}
    for component, label in enumerate(labels):
        indices = block_indices(residual.size, component)
        scale = np.finfo(np.float64).tiny
        for vector in references:
            scale = max(scale, float(np.max(np.abs(vector[indices]), initial=0.0)))
        result[label] = float(np.max(np.abs(residual[indices]), initial=0.0)) / scale
    result["RU"] = max(result["RU_X"], result["RU_Y"])
    result["maximum"] = max(result.values())
    return result


def guard_audit(
    matrix: sp.csc_matrix,
    mesh: Any,
    residual_full: np.ndarray,
    free: np.ndarray,
) -> dict[str, float]:
    counts = np.zeros(mesh.ndofs, dtype=np.float64)
    for edofs in mesh.edofs:
        counts[edofs] += 1.0
    physical = matrix - sp.diags(KSTAB * counts, format="csc")
    variable_scales = parent.variable_scales(mesh.ndofs)
    row_scales = parent.row_residual_scales(physical, variable_scales)
    raw_hat = sp.diags(1.0 / row_scales) @ matrix @ sp.diags(variable_scales)
    physical_hat = sp.diags(1.0 / row_scales) @ physical @ sp.diags(variable_scales)
    eta_guard = float(spla.norm(raw_hat - physical_hat)) / max(
        float(spla.norm(physical_hat)), np.finfo(np.float64).tiny
    )
    if free.size == 0:
        return {
            "eta_guard": eta_guard,
            "eta_correction": 0.0,
            "raw_correction_norm": 0.0,
            "physical_correction_norm": 0.0,
        }
    raw_free = matrix[free][:, free].tocsc()
    physical_free = physical[free][:, free].tocsc()
    rhs = -residual_full[free]
    raw_update = spla.spsolve(raw_free, rhs)
    physical_update = spla.spsolve(physical_free, rhs)
    scaled_raw = raw_update / variable_scales[free]
    scaled_physical = physical_update / variable_scales[free]
    eta_correction = relative_vector_difference(scaled_raw, scaled_physical)
    return {
        "eta_guard": eta_guard,
        "eta_correction": eta_correction,
        "raw_correction_norm": float(np.max(np.abs(scaled_raw), initial=0.0)),
        "physical_correction_norm": float(np.max(np.abs(scaled_physical), initial=0.0)),
    }


def run_case(
    dll: Path,
    nx: int,
    ny: int,
    increments: int,
    dtime: float,
) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, np.ndarray]]:
    bridge = parent.UELBridge(dll)
    mesh = parent.structured_mesh(nx, ny, WIDTH, HEIGHT)
    props = parent.material_props()
    material_assertions(props)
    committed = manufactured_state(mesh, 0.0)
    svars = parent.build_svars(mesh, committed, props, initial=True)
    records: list[dict[str, Any]] = []
    arrays: dict[str, np.ndarray] = {}

    for increment in range(1, increments + 1):
        time_s = increment * dtime
        current = manufactured_state(mesh, time_s)
        committed_snapshot = committed.copy()
        svars_snapshot = svars.copy()
        assembly = parent.assemble(
            bridge, mesh, current, committed, svars, props, time_s, dtime, increment
        )
        replay = manual_assembly(
            bridge, mesh, current, committed, svars, props, time_s, dtime, increment
        )
        matrix_parity = normalized_max(assembly.matrix.toarray(), replay.matrix.toarray())
        rhs_parity = normalized_max(assembly.rhs, replay.rhs)
        candidate_parity = normalized_max(assembly.candidate_svars, replay.candidate_svars)

        quadrature = quadrature_forcing(mesh, time_s, props)
        closed = closed_form_forcing(mesh, time_s, props)
        volume_oracle = normalized_max(quadrature.volume, closed.volume)
        boundary_oracle = normalized_max(quadrature.boundary, closed.boundary)

        internal = -assembly.rhs
        residual_dirichlet = internal - quadrature.volume
        residual_full = residual_dirichlet - quadrature.boundary
        fixed = boundary_fixed_dofs(mesh, current)
        free = parent.free_dofs(mesh, fixed)
        free_scale = np.maximum(
            np.finfo(np.float64).tiny,
            np.maximum(np.abs(internal[free]), np.abs(quadrature.volume[free])),
        )
        free_residual = float(
            np.max(np.abs(residual_dirichlet[free]) / free_scale, initial=0.0)
        )
        block_metrics = block_relative_residual(
            residual_full, internal, quadrature.volume, quadrature.boundary
        )
        reaction_difference = block_relative_residual(
            residual_dirichlet - quadrature.boundary,
            residual_dirichlet,
            quadrature.boundary,
        )["maximum"]

        expected = expected_svars(mesh, current, props)
        svars_difference = svars_semantic_difference(assembly.candidate_svars, expected)
        state_unchanged = bool(
            np.array_equal(committed, committed_snapshot)
            and np.array_equal(svars, svars_snapshot)
        )
        branch = parent.branch_and_finite_audit(mesh, current, props)
        guard = guard_audit(assembly.matrix, mesh, residual_full, free)
        finite = bool(
            assembly.finite
            and replay.finite
            and np.isfinite(quadrature.volume).all()
            and np.isfinite(quadrature.boundary).all()
            and np.isfinite(residual_full).all()
            and all(math.isfinite(float(value)) for value in guard.values())
        )
        passed = bool(
            matrix_parity <= PARITY_LIMIT
            and rhs_parity <= PARITY_LIMIT
            and candidate_parity <= PARITY_LIMIT
            and volume_oracle <= PARITY_LIMIT
            and boundary_oracle <= PARITY_LIMIT
            and free_residual <= RESIDUAL_LIMIT
            and block_metrics["RU"] <= RESIDUAL_LIMIT
            and block_metrics["RP"] <= RESIDUAL_LIMIT
            and block_metrics["RS"] <= RESIDUAL_LIMIT
            and reaction_difference <= REACTION_LIMIT
            and svars_difference <= SVARS_LIMIT
            and state_unchanged
            and branch["branch_distance_ratio"] > 10.0
            and branch["branch_crossing_count"] == 0
            and guard["eta_guard"] <= GUARD_LIMIT
            and guard["eta_correction"] <= CORRECTION_LIMIT
            and finite
        )
        record: dict[str, Any] = {
            "increment": increment,
            "time_s": time_s,
            "dtime_s": dtime,
            "nx": nx,
            "ny": ny,
            "free_dofs": int(free.size),
            "matrix_parity": matrix_parity,
            "rhs_parity": rhs_parity,
            "candidate_svars_replay_parity": candidate_parity,
            "volume_quadrature_closed_form": volume_oracle,
            "boundary_quadrature_closed_form": boundary_oracle,
            "free_residual": free_residual,
            "ru_residual": block_metrics["RU"],
            "rp_residual": block_metrics["RP"],
            "rs_residual": block_metrics["RS"],
            "all_residual": block_metrics["maximum"],
            "reaction_boundary_difference": reaction_difference,
            "svars_semantic_difference": svars_difference,
            "state_noninterference": state_unchanged,
            "branch_distance_ratio": branch["branch_distance_ratio"],
            "branch_crossing_count": branch["branch_crossing_count"],
            "saturation_min": branch["saturation_min"],
            "saturation_max": branch["saturation_max"],
            "eta_guard": guard["eta_guard"],
            "eta_correction": guard["eta_correction"],
            "raw_correction_norm": guard["raw_correction_norm"],
            "physical_correction_norm": guard["physical_correction_norm"],
            "finite": finite,
            "pass": passed,
        }
        records.append(record)
        prefix = f"increment_{increment}"
        arrays[f"{prefix}_internal"] = internal
        arrays[f"{prefix}_volume"] = quadrature.volume
        arrays[f"{prefix}_boundary"] = quadrature.boundary
        arrays[f"{prefix}_residual_dirichlet"] = residual_dirichlet
        arrays[f"{prefix}_residual_full"] = residual_full
        arrays[f"{prefix}_state"] = current
        arrays[f"{prefix}_candidate_svars"] = assembly.candidate_svars
        committed = current.copy()
        svars = assembly.candidate_svars.copy()

    summary = {
        "schema_version": "1.0",
        "status": "PASS" if all(record["pass"] for record in records) else "FAIL",
        "nx": nx,
        "ny": ny,
        "increments": increments,
        "dtime_s": dtime,
        "records": len(records),
        "maximum_residual": max(record["all_residual"] for record in records),
        "maximum_reaction_difference": max(
            record["reaction_boundary_difference"] for record in records
        ),
        "maximum_svars_difference": max(
            record["svars_semantic_difference"] for record in records
        ),
        "maximum_eta_guard": max(record["eta_guard"] for record in records),
        "maximum_eta_correction": max(
            record["eta_correction"] for record in records
        ),
        "state_mutation_count": sum(not record["state_noninterference"] for record in records),
        "finite": all(record["finite"] for record in records),
    }
    return summary, records, arrays


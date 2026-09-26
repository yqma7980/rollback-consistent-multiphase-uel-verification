from __future__ import annotations

import ctypes
import hashlib
import json
import math
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla


NEN = 4
NDOF_NODE = 4
NDOF_EL = 16
NSVARS = 192
NPROPS = 27
U_SCALE = 1.0e-5
P_SCALE = 1.0e7
S_SCALE = 1.0e-1
KSTAB = 1.0e-12
OUTPUT_TIMES = (15.0, 60.0, 150.0, 300.0, 600.0)
DLL_DIRECTORY_HANDLES: list[object] = []


I5_ENVIRONMENT = {
    "DBG_AUDIT_MODE": "off",
    "DBG_MECH_RHS_SIGN": "-1",
    "DBG_FIELD_CAPACITY_REG": "0",
    "DBG_P_CAPACITY_REG": "0",
    "DBG_S_CAPACITY_REG": "0",
    "DBG_FIELD_ANCHOR_REG": "0",
    "DBG_P_ANCHOR_REG": "0",
    "DBG_S_ANCHOR_REG": "0",
    "DBG_REG_P_DIAG": "0",
    "DBG_REG_S_DIAG": "0",
    "DBG_R1B_PEQ_CAPREF": "1",
    "DBG_R1B_PEQ_CAPREF_RAMP": "1",
    "DBG_CAPRAMP_MODE": "constant",
    "DBG_CAPRAMP_LAMBDA": "1.0",
    "DBG_CAPRAMP_STATE_SEED": "1",
    "DBG_CAPRAMP_STATE_SEED_FORCE": "0",
    "DBG_CAPRAMP_FORCE_SCALE": "1.0",
    "DBG_CAPRAMP_TANGENT_SCALE": "0.75",
    "DBG_CAPRAMP_FORCE_SIGN": "1.0",
    "DBG_CP179B2_TAN_RAMP": "0",
    "DBG_CAPRAMP_WELLB_FORCE_REG": "0",
    "DBG_PC_SLOPE_CAP_REG": "0",
    "DBG_CAPRAMP_SN_JUMP_FILTER": "0",
    "DBG_CAPRAMP_PC_FRONT_REG": "0",
    "DBG_CAPRAMP_FRONT_JUMP_REG": "0",
    "DBG_CAPRAMP_FRONT_TFILTER": "0",
    "DBG_CAPRAMP_FRONT_RU_REG": "0",
    "DBG_CAPRAMP_INVALID_MASK": "0",
    "DBG_FRONT_PNEWDT": "0",
    "DBG_MOBILITY_CONTINUITY": "1",
    "DBG_MOBILITY_MIN_KINC": "999999",
    "DBG_MOBILITY_SPLIT_MODE": "0",
    "DBG_MOBILITY_SAFE_OLD_INPUTS": "0",
    "DBG_STATE_CSV": "0",
    "DBG_LOC_ELEM_FILE": "",
    "DBG_LOC_OUTFILE": "",
}


def configure_environment() -> None:
    for key in list(os.environ):
        if key.startswith("DBG_") or key.startswith("WP08A_"):
            os.environ.pop(key, None)
    os.environ.update(I5_ENVIRONMENT)
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest().upper()


def normalized_max(a: np.ndarray, b: np.ndarray) -> float:
    den = np.maximum(1.0, np.maximum(np.abs(a), np.abs(b)))
    return float(np.max(np.abs(a - b) / den)) if a.size else 0.0


def material_props() -> np.ndarray:
    p = np.zeros(NPROPS, dtype=np.float64)
    p[:22] = (
        2.5e10,
        0.3,
        1.0,
        1.0e-6,
        1.0e-3,
        700.0,
        1.0e-3,
        0.20,
        0.05,
        1.0e4,
        2.0,
        2.0,
        2.0,
        0.01,
        0.10,
        6.0e-12,
        0.0,
        0.0,
        0.0,
        0.0,
        1.0e-20,
        1.0e-8,
    )
    return p


class UELBridge:
    def __init__(self, dll: Path):
        configure_environment()
        for directory in (
            Path(r"C:\Program Files (x86)\Intel\oneAPI\compiler\2024.2\bin"),
            Path(r"C:\Program Files (x86)\Intel\oneAPI\2024.2\bin"),
        ):
            if directory.is_dir() and hasattr(os, "add_dll_directory"):
                DLL_DIRECTORY_HANDLES.append(os.add_dll_directory(str(directory)))
        self.dll_path = dll.resolve()
        self.lib = ctypes.CDLL(str(self.dll_path))
        ptr = ctypes.POINTER(ctypes.c_double)
        self.lib.wp21_uel_eval.argtypes = [
            ptr,
            ptr,
            ptr,
            ptr,
            ptr,
            ptr,
            ptr,
            ptr,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ptr,
        ]
        self.lib.wp21_uel_eval.restype = None

    def evaluate(
        self,
        coords: np.ndarray,
        current: np.ndarray,
        committed: np.ndarray,
        svars_committed: np.ndarray,
        props: np.ndarray,
        total_time: float,
        dtime: float,
        kinc: int,
        jelem: int,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
        c = np.ascontiguousarray
        rhs = np.empty(NDOF_EL, dtype=np.float64)
        matrix_flat = np.empty(NDOF_EL * NDOF_EL, dtype=np.float64)
        sv_in = c(svars_committed, dtype=np.float64)
        sv_out = np.empty(NSVARS, dtype=np.float64)
        props_c = c(props, dtype=np.float64)
        coords_c = c(coords.reshape(-1), dtype=np.float64)
        current_c = c(current, dtype=np.float64)
        committed_c = c(committed, dtype=np.float64)
        pnewdt = np.zeros(1, dtype=np.float64)
        ptr = ctypes.POINTER(ctypes.c_double)
        self.lib.wp21_uel_eval(
            rhs.ctypes.data_as(ptr),
            matrix_flat.ctypes.data_as(ptr),
            sv_in.ctypes.data_as(ptr),
            sv_out.ctypes.data_as(ptr),
            props_c.ctypes.data_as(ptr),
            coords_c.ctypes.data_as(ptr),
            current_c.ctypes.data_as(ptr),
            committed_c.ctypes.data_as(ptr),
            total_time,
            total_time,
            dtime,
            600.0,
            1,
            kinc,
            jelem,
            pnewdt.ctypes.data_as(ptr),
        )
        return rhs, matrix_flat.reshape(NDOF_EL, NDOF_EL), sv_out, float(pnewdt[0])


@dataclass(frozen=True)
class Mesh:
    nx: int
    ny: int
    nodes: np.ndarray
    connectivity: np.ndarray
    edofs: np.ndarray
    rows: np.ndarray
    cols: np.ndarray
    top_nodes: np.ndarray
    bottom_nodes: np.ndarray
    left_nodes: np.ndarray
    right_nodes: np.ndarray

    @property
    def nnodes(self) -> int:
        return int(self.nodes.shape[0])

    @property
    def nelements(self) -> int:
        return int(self.connectivity.shape[0])

    @property
    def ndofs(self) -> int:
        return self.nnodes * NDOF_NODE


def structured_mesh(nx: int, ny: int, width: float = 0.025, height: float = 0.1) -> Mesh:
    xs = np.linspace(0.0, width, nx + 1)
    ys = np.linspace(0.0, height, ny + 1)
    nodes = np.array([(x, y) for y in ys for x in xs], dtype=np.float64)
    conn: list[list[int]] = []
    for j in range(ny):
        for i in range(nx):
            n0 = j * (nx + 1) + i
            conn.append([n0, n0 + 1, n0 + nx + 2, n0 + nx + 1])
    connectivity = np.asarray(conn, dtype=np.int64)
    edofs = np.empty((len(conn), NDOF_EL), dtype=np.int64)
    for e, element in enumerate(connectivity):
        edofs[e] = [NDOF_NODE * node + dof for node in element for dof in range(4)]
    rows = np.repeat(edofs, NDOF_EL, axis=1).reshape(-1)
    cols = np.tile(edofs, (1, NDOF_EL)).reshape(-1)
    tol = 1.0e-14
    return Mesh(
        nx,
        ny,
        nodes,
        connectivity,
        edofs,
        rows,
        cols,
        np.flatnonzero(np.abs(nodes[:, 1] - height) <= tol),
        np.flatnonzero(np.abs(nodes[:, 1]) <= tol),
        np.flatnonzero(np.abs(nodes[:, 0]) <= tol),
        np.flatnonzero(np.abs(nodes[:, 0] - width) <= tol),
    )


def shape_q4(xi: float, eta: float) -> tuple[np.ndarray, np.ndarray]:
    n = 0.25 * np.array(
        [
            (1.0 - xi) * (1.0 - eta),
            (1.0 + xi) * (1.0 - eta),
            (1.0 + xi) * (1.0 + eta),
            (1.0 - xi) * (1.0 + eta),
        ]
    )
    grad = 0.25 * np.array(
        [
            (-(1.0 - eta), -(1.0 - xi)),
            (1.0 - eta, -(1.0 + xi)),
            (1.0 + eta, 1.0 + xi),
            (-(1.0 + eta), 1.0 - xi),
        ]
    )
    return n, grad


def closure_values(pw: float, sn: float, props: np.ndarray) -> dict[str, float]:
    sw = 1.0 - sn
    ds = max(1.0e-12, 1.0 - props[7] - props[8])
    se_raw = (sw - props[7]) / ds
    se = min(1.0 - 1.0e-6, max(1.0e-6, se_raw))
    dse = -1.0 / ds if 1.0e-6 < se_raw < 1.0 - 1.0e-6 else 0.0
    pc = props[9] * (se ** (-1.0 / props[10]) - 1.0)
    dpc = -(props[9] / props[10]) * se ** (-1.0 / props[10] - 1.0) * dse
    krw = se ** props[11]
    krn = (1.0 - se) ** props[12]
    chi = 1.0 - se
    peq = pw + chi * pc
    return {
        "sw": sw,
        "se_raw": se_raw,
        "se": se,
        "pc": pc,
        "dpc": dpc,
        "krw": krw,
        "krn": krn,
        "peq": peq,
        "branch_distance": min(se_raw - 1.0e-6, 1.0 - 1.0e-6 - se_raw),
    }


def initial_state(mesh: Mesh, props: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    x = np.zeros(mesh.ndofs, dtype=np.float64)
    young, nu, alpha = props[0], props[1], props[2]
    modulus = young * (1.0 - nu) / ((1.0 + nu) * (1.0 - 2.0 * nu))
    x[1::4] = alpha * 12.0e6 * mesh.nodes[:, 1] / modulus
    x[2::4] = 12.0e6
    x[3::4] = 0.25
    svars = build_svars(mesh, x, props, initial=True)
    return x, svars


def build_svars(mesh: Mesh, x: np.ndarray, props: np.ndarray, initial: bool) -> np.ndarray:
    result = np.zeros((mesh.nelements, NSVARS), dtype=np.float64)
    gauss = 1.0 / math.sqrt(3.0)
    points = ((-gauss, -gauss), (gauss, -gauss), (gauss, gauss), (-gauss, gauss))
    young, nu = props[0], props[1]
    lam = young * nu / ((1.0 + nu) * (1.0 - 2.0 * nu))
    shear = young / (2.0 * (1.0 + nu))
    for e, nodes in enumerate(mesh.connectivity):
        coords = mesh.nodes[nodes]
        ue = x[mesh.edofs[e]]
        ux, uy, pw_nodes, sn_nodes = ue[0::4], ue[1::4], ue[2::4], ue[3::4]
        for gp, (xi, eta) in enumerate(points):
            n, grad_ref = shape_q4(xi, eta)
            jac = coords.T @ grad_ref
            grad = grad_ref @ np.linalg.inv(jac)
            exx = float(grad[:, 0] @ ux)
            eyy = float(grad[:, 1] @ uy)
            gxy = float(grad[:, 1] @ ux + grad[:, 0] @ uy)
            epsv = exx + eyy
            pw = float(n @ pw_nodes)
            sn = float(n @ sn_nodes)
            c = closure_values(pw, sn, props)
            sigxx = (lam + 2.0 * shear) * exx + lam * eyy
            sigyy = lam * exx + (lam + 2.0 * shear) * eyy
            sigxy = shear * gxy
            off = 48 * gp
            result[e, off : off + 14] = (
                pw,
                sn,
                c["sw"],
                c["pc"],
                c["peq"],
                epsv,
                0.15,
                props[15],
                1.0e-9,
                sigxx,
                sigyy,
                sigxy,
                c["peq"] - pw if initial else result[e, off + 12],
                1.0,
            )
    return result


def boundary_values(mesh: Mesh, benchmark: str, total_time: float) -> dict[int, float]:
    ramp = min(total_time / 60.0, 1.0)
    fixed: dict[int, float] = {}
    for node in range(mesh.nnodes):
        fixed[4 * node] = 0.0
    for node in mesh.bottom_nodes:
        fixed[4 * int(node) + 1] = 0.0
    for node in mesh.top_nodes:
        xcoord = mesh.nodes[int(node), 0]
        if benchmark == "A":
            pressure = 12.0e6 - 0.5e6 * ramp
        else:
            pressure = 12.0e6 - 0.5e6 * ramp * (
                1.0 + 0.1 * math.cos(2.0 * math.pi * xcoord / 0.025)
            )
        fixed[4 * int(node) + 2] = pressure
    if benchmark == "A":
        for node in range(mesh.nnodes):
            fixed[4 * node + 3] = 0.25
    else:
        for node in mesh.top_nodes:
            xcoord = mesh.nodes[int(node), 0]
            saturation = 0.25 + 0.05 * ramp * (
                0.9 + 0.1 * math.cos(2.0 * math.pi * xcoord / 0.025)
            )
            fixed[4 * int(node) + 3] = saturation
    return fixed


def apply_constraints(x: np.ndarray, fixed: dict[int, float]) -> None:
    for dof, value in fixed.items():
        x[dof] = value


def free_dofs(mesh: Mesh, fixed: dict[int, float]) -> np.ndarray:
    mask = np.ones(mesh.ndofs, dtype=bool)
    mask[np.fromiter(fixed.keys(), dtype=np.int64)] = False
    return np.flatnonzero(mask)


def variable_scales(ndofs: int) -> np.ndarray:
    scales = np.empty(ndofs, dtype=np.float64)
    scales[0::4] = U_SCALE
    scales[1::4] = U_SCALE
    scales[2::4] = P_SCALE
    scales[3::4] = S_SCALE
    return scales


@dataclass
class Assembly:
    rhs: np.ndarray
    matrix: sp.csc_matrix
    candidate_svars: np.ndarray
    element_rhs: np.ndarray
    pnewdt_min: float
    finite: bool


def assemble(
    bridge: UELBridge,
    mesh: Mesh,
    current: np.ndarray,
    committed: np.ndarray,
    svars_committed: np.ndarray,
    props: np.ndarray,
    total_time: float,
    dtime: float,
    kinc: int,
) -> Assembly:
    rhs = np.zeros(mesh.ndofs, dtype=np.float64)
    values = np.empty(mesh.nelements * NDOF_EL * NDOF_EL, dtype=np.float64)
    candidate = np.empty_like(svars_committed)
    element_rhs = np.empty((mesh.nelements, NDOF_EL), dtype=np.float64)
    pnewdt_min = math.inf
    finite = True
    for e in range(mesh.nelements):
        edofs = mesh.edofs[e]
        local_rhs, local_matrix, local_svars, pnewdt = bridge.evaluate(
            mesh.nodes[mesh.connectivity[e]],
            current[edofs],
            committed[edofs],
            svars_committed[e],
            props,
            total_time,
            dtime,
            kinc,
            e + 1,
        )
        np.add.at(rhs, edofs, local_rhs)
        start = e * NDOF_EL * NDOF_EL
        values[start : start + NDOF_EL * NDOF_EL] = local_matrix.reshape(-1)
        candidate[e] = local_svars
        element_rhs[e] = local_rhs
        pnewdt_min = min(pnewdt_min, pnewdt)
        finite = finite and bool(
            np.isfinite(local_rhs).all()
            and np.isfinite(local_matrix).all()
            and np.isfinite(local_svars).all()
            and np.max(np.abs(local_rhs), initial=0.0) <= 1.0e100
            and np.max(np.abs(local_matrix), initial=0.0) <= 1.0e100
            and np.max(np.abs(local_svars), initial=0.0) <= 1.0e100
        )
    matrix = sp.coo_matrix(
        (values, (mesh.rows, mesh.cols)), shape=(mesh.ndofs, mesh.ndofs)
    ).tocsc()
    matrix.sum_duplicates()
    matrix.sort_indices()
    finite = finite and bool(np.isfinite(rhs).all() and np.isfinite(matrix.data).all())
    return Assembly(rhs, matrix, candidate, element_rhs, pnewdt_min, finite)


def row_residual_scales(matrix: sp.csc_matrix, scales: np.ndarray) -> np.ndarray:
    result = np.asarray(abs(matrix) @ scales).reshape(-1)
    return np.maximum(1.0, result)


def scaled_residual_norm(
    rhs: np.ndarray, matrix: sp.csc_matrix, free: np.ndarray, scales: np.ndarray
) -> tuple[float, np.ndarray]:
    local_matrix = matrix[free][:, free]
    row_scales = row_residual_scales(local_matrix, scales[free])
    value = float(np.max(np.abs(rhs[free]) / row_scales, initial=0.0))
    return value, row_scales


def normwise_backward_error(
    matrix: sp.csc_matrix, update: np.ndarray, rhs: np.ndarray
) -> float:
    defect = matrix @ update - rhs
    numerator = float(np.linalg.norm(defect, ord=np.inf))
    matrix_norm = float(spla.norm(matrix, ord=np.inf))
    denominator = matrix_norm * float(np.linalg.norm(update, ord=np.inf))
    denominator += float(np.linalg.norm(rhs, ord=np.inf))
    return numerator / max(denominator, np.finfo(np.float64).tiny)


def scaled_condition_estimate(
    matrix: sp.csc_matrix,
    lu: Any,
    xscale: np.ndarray,
    rscale: np.ndarray,
) -> float:
    scaled = sp.diags(1.0 / rscale) @ matrix @ sp.diags(xscale)
    norm_a = float(spla.norm(scaled, ord=1))
    n = matrix.shape[0]

    def inverse_matvec(vector: np.ndarray) -> np.ndarray:
        return lu.solve(rscale * vector) / xscale

    def inverse_rmatvec(vector: np.ndarray) -> np.ndarray:
        return rscale * lu.solve(vector / xscale, trans="T")

    inverse = spla.LinearOperator(
        (n, n),
        matvec=inverse_matvec,
        rmatvec=inverse_rmatvec,
        dtype=np.float64,
    )
    return norm_a * float(spla.onenormest(inverse, t=2, itmax=5))


@dataclass
class IncrementResult:
    accepted: bool
    state: np.ndarray
    svars: np.ndarray
    final_assembly: Assembly
    iterations: list[dict[str, float | int | bool]]
    failure: str


def solve_increment(
    bridge: UELBridge,
    mesh: Mesh,
    benchmark: str,
    committed: np.ndarray,
    svars_committed: np.ndarray,
    props: np.ndarray,
    total_time: float,
    dtime: float,
    kinc: int,
) -> IncrementResult:
    fixed = boundary_values(mesh, benchmark, total_time)
    free = free_dofs(mesh, fixed)
    scales = variable_scales(mesh.ndofs)
    trial = committed.copy()
    apply_constraints(trial, fixed)
    current_assembly = assemble(
        bridge,
        mesh,
        trial,
        committed,
        svars_committed,
        props,
        total_time,
        dtime,
        kinc,
    )
    history: list[dict[str, float | int | bool]] = []
    failure = ""
    for iteration in range(1, 21):
        if not current_assembly.finite:
            failure = "NONFINITE_ASSEMBLY"
            break
        matrix_free = current_assembly.matrix[free][:, free].tocsc()
        rhs_free = current_assembly.rhs[free]
        pre_residual, rscale = scaled_residual_norm(
            current_assembly.rhs, current_assembly.matrix, free, scales
        )
        try:
            lu = spla.splu(matrix_free, permc_spec="COLAMD")
            update_free = lu.solve(rhs_free)
        except Exception as exc:
            failure = f"LINEAR_SOLVE_FAILURE:{type(exc).__name__}"
            break
        backward = normwise_backward_error(matrix_free, update_free, rhs_free)
        condition = scaled_condition_estimate(
            matrix_free, lu, scales[free], rscale
        )
        update_norm = float(
            np.max(np.abs(update_free) / scales[free], initial=0.0)
        )
        next_trial = trial.copy()
        next_trial[free] += update_free
        apply_constraints(next_trial, fixed)
        next_assembly = assemble(
            bridge,
            mesh,
            next_trial,
            committed,
            svars_committed,
            props,
            total_time,
            dtime,
            kinc,
        )
        post_residual, _ = scaled_residual_norm(
            next_assembly.rhs, next_assembly.matrix, free, scales
        )
        history.append(
            {
                "increment": kinc,
                "time_s": total_time,
                "iteration": iteration,
                "pre_scaled_residual": pre_residual,
                "post_scaled_residual": post_residual,
                "scaled_update": update_norm,
                "linear_backward_error": backward,
                "condition_estimate": condition,
                "factorizations": 1,
                "finite": bool(next_assembly.finite),
            }
        )
        if backward > 1.0e-13:
            failure = "LINEAR_BACKWARD_ERROR"
            current_assembly = next_assembly
            trial = next_trial
            break
        if not math.isfinite(condition) or condition > 1.0e12:
            failure = "CONDITION_ESTIMATE"
            current_assembly = next_assembly
            trial = next_trial
            break
        trial = next_trial
        current_assembly = next_assembly
        if post_residual <= 1.0e-9 and update_norm <= 1.0e-9:
            return IncrementResult(
                True,
                trial,
                current_assembly.candidate_svars.copy(),
                current_assembly,
                history,
                "",
            )
    if not failure:
        failure = "MAX_NEWTON_20"
    return IncrementResult(
        False,
        trial,
        svars_committed.copy(),
        current_assembly,
        history,
        failure,
    )


def element_kinematics(
    mesh: Mesh, element_index: int, state: np.ndarray, xi: float, eta: float
) -> dict[str, Any]:
    nodes = mesh.connectivity[element_index]
    coords = mesh.nodes[nodes]
    values = state[mesh.edofs[element_index]]
    n, grad_ref = shape_q4(xi, eta)
    jac = coords.T @ grad_ref
    detj = float(np.linalg.det(jac))
    grad = grad_ref @ np.linalg.inv(jac)
    ux, uy = values[0::4], values[1::4]
    pw_nodes, sn_nodes = values[2::4], values[3::4]
    return {
        "n": n,
        "grad": grad,
        "detj": detj,
        "pw": float(n @ pw_nodes),
        "sn": float(n @ sn_nodes),
        "grad_pw": grad.T @ pw_nodes,
        "grad_sn": grad.T @ sn_nodes,
        "epsv": float(grad[:, 0] @ ux + grad[:, 1] @ uy),
    }


def volume_balance_terms(
    mesh: Mesh,
    previous: np.ndarray,
    current: np.ndarray,
    props: np.ndarray,
    dtime: float,
) -> dict[str, float]:
    gauss = 1.0 / math.sqrt(3.0)
    points = ((-gauss, -gauss), (gauss, -gauss), (gauss, gauss), (-gauss, gauss))
    rp_storage = 0.0
    rp_strain = 0.0
    rs_storage = 0.0
    rs_strain = 0.0
    for e in range(mesh.nelements):
        for xi, eta in points:
            old = element_kinematics(mesh, e, previous, xi, eta)
            new = element_kinematics(mesh, e, current, xi, eta)
            dvol = new["detj"]
            rp_storage += props[3] * (new["pw"] - old["pw"]) / dtime * dvol
            rp_strain += props[2] * (new["epsv"] - old["epsv"]) / dtime * dvol
            rs_storage += (
                props[5]
                * 0.15
                * (new["sn"] - old["sn"])
                / dtime
                * dvol
            )
            rs_strain += (
                props[5]
                * props[13]
                * 0.15
                * new["sn"]
                * (new["epsv"] - old["epsv"])
                / dtime
                * dvol
            )
    return {
        "rp_storage": rp_storage,
        "rp_strain": rp_strain,
        "rs_storage": rs_storage,
        "rs_strain": rs_strain,
    }


def boundary_flux_quadrature(
    mesh: Mesh, state: np.ndarray, props: np.ndarray
) -> dict[str, float]:
    gauss = 1.0 / math.sqrt(3.0)
    sample = (-gauss, gauss)
    qw_total = 0.0
    qn_total = 0.0
    for e in range(mesh.nelements):
        i = e % mesh.nx
        j = e // mesh.nx
        edges: list[tuple[str, tuple[float, float], np.ndarray, float]] = []
        dx = 0.025 / mesh.nx
        dy = 0.1 / mesh.ny
        if j == 0:
            for s in sample:
                edges.append(("bottom", (s, -1.0), np.array([0.0, -1.0]), dx / 2.0))
        if j == mesh.ny - 1:
            for s in sample:
                edges.append(("top", (s, 1.0), np.array([0.0, 1.0]), dx / 2.0))
        if i == 0:
            for s in sample:
                edges.append(("left", (-1.0, s), np.array([-1.0, 0.0]), dy / 2.0))
        if i == mesh.nx - 1:
            for s in sample:
                edges.append(("right", (1.0, s), np.array([1.0, 0.0]), dy / 2.0))
        for _name, (xi, eta), normal, edge_jacobian in edges:
            point = element_kinematics(mesh, e, state, xi, eta)
            closure = closure_values(point["pw"], point["sn"], props)
            lambda_w = props[15] * closure["krw"] / props[4]
            lambda_n = props[5] * props[15] * closure["krn"] / props[6]
            qw = -lambda_w * point["grad_pw"]
            qn = -lambda_n * (
                point["grad_pw"] + closure["dpc"] * point["grad_sn"]
            )
            qw_total += float(qw @ normal) * edge_jacobian
            qn_total += float(qn @ normal) * edge_jacobian
    return {"rp_boundary_flux_quadrature": qw_total, "rs_boundary_flux_quadrature": qn_total}


def balance_characteristic_scales(props: np.ndarray) -> tuple[float, float]:
    width, height = 0.025, 0.1
    young, nu, alpha = props[0], props[1], props[2]
    modulus = young * (1.0 - nu) / ((1.0 + nu) * (1.0 - 2.0 * nu))
    pressure_rate = 0.5e6 / 60.0
    strain_rate = alpha * pressure_rate / modulus
    initial = closure_values(12.0e6, 0.25, props)
    rp_storage = width * height * (
        props[3] * pressure_rate + alpha * strain_rate
    )
    rp_flux = width * props[15] * initial["krw"] / props[4] * 0.5e6 / height
    rs_storage = width * height * (
        props[5] * 0.15 * 0.05 / 60.0
        + props[5] * props[13] * 0.15 * 0.30 * strain_rate
    )
    rs_flux = (
        width
        * props[5]
        * props[15]
        * initial["krn"]
        / props[6]
        * 0.5e6
        / height
    )
    return max(abs(rp_storage), abs(rp_flux), 1.0e-30), max(
        abs(rs_storage), abs(rs_flux), 1.0e-30
    )


def native_balance_ledger(
    mesh: Mesh,
    benchmark: str,
    previous: np.ndarray,
    current: np.ndarray,
    props: np.ndarray,
    dtime: float,
    final_assembly: Assembly,
    increment: int,
    total_time: float,
) -> dict[str, float | int | str]:
    terms = volume_balance_terms(mesh, previous, current, props, dtime)
    flux = boundary_flux_quadrature(mesh, current, props)
    rp_scale, rs_scale = balance_characteristic_scales(props)
    p_all = np.arange(2, mesh.ndofs, 4)
    s_all = np.arange(3, mesh.ndofs, 4)
    p_top = 4 * mesh.top_nodes + 2
    s_top = 4 * mesh.top_nodes + 3
    rp_reaction = float(np.sum(final_assembly.rhs[p_top]))
    rs_reaction = float(np.sum(final_assembly.rhs[s_top]))
    rp_rate = terms["rp_storage"] + terms["rp_strain"]
    rs_rate = terms["rs_storage"] + terms["rs_strain"]
    rp_residual_sum = float(-np.sum(final_assembly.rhs[p_all]))
    rs_residual_sum = float(-np.sum(final_assembly.rhs[s_all]))
    return {
        "benchmark": benchmark,
        "increment": increment,
        "time_s": total_time,
        "dtime_s": dtime,
        "accepted_flag": 1,
        "rp_storage": terms["rp_storage"],
        "rp_strain": terms["rp_strain"],
        "rp_source": 0.0,
        "rp_boundary_flux_quadrature": flux["rp_boundary_flux_quadrature"],
        "rp_boundary_flux_reaction": rp_reaction,
        "rp_native_closure": rp_rate + flux["rp_boundary_flux_quadrature"],
        "rp_ledger_to_residual": rp_rate - rp_residual_sum,
        "rp_quadrature_reaction_difference": flux[
            "rp_boundary_flux_quadrature"
        ]
        - rp_reaction,
        "rp_characteristic_scale": rp_scale,
        "rs_storage": terms["rs_storage"],
        "rs_strain": terms["rs_strain"],
        "rs_source": 0.0,
        "rs_boundary_flux_quadrature": flux["rs_boundary_flux_quadrature"],
        "rs_boundary_flux_reaction": rs_reaction,
        "rs_native_closure": rs_rate + flux["rs_boundary_flux_quadrature"],
        "rs_ledger_to_residual": rs_rate - rs_residual_sum,
        "rs_quadrature_reaction_difference": flux[
            "rs_boundary_flux_quadrature"
        ]
        - rs_reaction,
        "rs_characteristic_scale": rs_scale,
        "rs_evidence_role": (
            "CONSTRAINT_DIAGNOSTIC_ONLY"
            if benchmark == "A"
            else "NONWETTING_NATIVE_BALANCE"
        ),
    }


def branch_and_finite_audit(
    mesh: Mesh, state: np.ndarray, props: np.ndarray
) -> dict[str, float | int | bool]:
    gauss = 1.0 / math.sqrt(3.0)
    points = ((-gauss, -gauss), (gauss, -gauss), (gauss, gauss), (-gauss, gauss))
    min_distance = math.inf
    sn_min = math.inf
    sn_max = -math.inf
    finite = bool(np.isfinite(state).all() and np.max(np.abs(state)) <= 1.0e100)
    for e in range(mesh.nelements):
        for xi, eta in points:
            point = element_kinematics(mesh, e, state, xi, eta)
            closure = closure_values(point["pw"], point["sn"], props)
            min_distance = min(min_distance, closure["branch_distance"])
            sn_min = min(sn_min, point["sn"])
            sn_max = max(sn_max, point["sn"])
    return {
        "branch_distance_ratio": min_distance / 1.0e-6,
        "branch_crossing_count": int(min_distance <= 0.0),
        "saturation_min": sn_min,
        "saturation_max": sn_max,
        "finite": finite,
    }


def peak_memory_bytes() -> int:
    try:
        import psutil

        return int(psutil.Process().memory_info().rss)
    except Exception:
        return 0

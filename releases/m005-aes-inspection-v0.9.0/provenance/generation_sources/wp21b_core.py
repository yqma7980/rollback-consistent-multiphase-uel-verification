from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
import scipy.sparse as sp


HERE = Path(__file__).resolve()
ORIGINAL_CORE = (
    HERE.parents[3] / "WP21" / "implementation" / "src" / "wp21_core.py"
)
SPEC = importlib.util.spec_from_file_location("_wp21_original_core", ORIGINAL_CORE)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Cannot load immutable WP21 core: {ORIGINAL_CORE}")
_original = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = _original
SPEC.loader.exec_module(_original)

for _name in dir(_original):
    if not _name.startswith("_"):
        globals()[_name] = getattr(_original, _name)


def stable_key_sequential_reduce(
    rows: np.ndarray, cols: np.ndarray, values: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Reduce duplicate global keys in raw-ordinal binary64 order."""
    if rows.shape != cols.shape or rows.shape != values.shape:
        raise ValueError("rows, cols, and values must have identical shapes")
    key_to_index: dict[tuple[int, int], int] = {}
    unique_rows: list[int] = []
    unique_cols: list[int] = []
    accumulators: list[np.float64] = []
    for ordinal in range(values.size):
        key = (int(rows[ordinal]), int(cols[ordinal]))
        index = key_to_index.get(key)
        if index is None:
            index = len(accumulators)
            key_to_index[key] = index
            unique_rows.append(key[0])
            unique_cols.append(key[1])
            accumulators.append(np.float64(0.0))
        accumulators[index] = np.float64(
            accumulators[index] + np.float64(values[ordinal])
        )
    return (
        np.asarray(unique_rows, dtype=np.int64),
        np.asarray(unique_cols, dtype=np.int64),
        np.asarray(accumulators, dtype=np.float64),
    )


def assembly_stream_audit(
    rows: np.ndarray, cols: np.ndarray, values: np.ndarray
) -> dict[str, int | bool]:
    unique_rows, unique_cols, unique_values = stable_key_sequential_reduce(
        rows, cols, values
    )
    key_count = len({(int(row), int(col)) for row, col in zip(rows, cols, strict=True)})
    return {
        "raw_contributions": int(values.size),
        "unique_keys": int(unique_values.size),
        "duplicated_contributions": int(values.size - unique_values.size),
        "key_count_exact": int(unique_values.size) == key_count,
        "explicit_zero_keys": int(np.count_nonzero(unique_values == 0.0)),
        "finite": bool(np.isfinite(unique_values).all()),
        "unique_row_count": int(unique_rows.size),
        "unique_col_count": int(unique_cols.size),
    }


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
    for element_index in range(mesh.nelements):
        edofs = mesh.edofs[element_index]
        local_rhs, local_matrix, local_svars, pnewdt = bridge.evaluate(
            mesh.nodes[mesh.connectivity[element_index]],
            current[edofs],
            committed[edofs],
            svars_committed[element_index],
            props,
            total_time,
            dtime,
            kinc,
            element_index + 1,
        )
        np.add.at(rhs, edofs, local_rhs)
        start = element_index * NDOF_EL * NDOF_EL
        values[start : start + NDOF_EL * NDOF_EL] = local_matrix.reshape(-1)
        candidate[element_index] = local_svars
        element_rhs[element_index] = local_rhs
        pnewdt_min = min(pnewdt_min, pnewdt)
        finite = finite and bool(
            np.isfinite(local_rhs).all()
            and np.isfinite(local_matrix).all()
            and np.isfinite(local_svars).all()
            and np.max(np.abs(local_rhs), initial=0.0) <= 1.0e100
            and np.max(np.abs(local_matrix), initial=0.0) <= 1.0e100
            and np.max(np.abs(local_svars), initial=0.0) <= 1.0e100
        )
    unique_rows, unique_cols, unique_values = stable_key_sequential_reduce(
        mesh.rows, mesh.cols, values
    )
    matrix = sp.csc_matrix(
        (unique_values, (unique_rows, unique_cols)),
        shape=(mesh.ndofs, mesh.ndofs),
    )
    matrix.sort_indices()
    finite = finite and bool(np.isfinite(rhs).all() and np.isfinite(matrix.data).all())
    return Assembly(rhs, matrix, candidate, element_rhs, pnewdt_min, finite)


# Original solver functions resolve this module-global at call time.
_original.assemble = assemble


from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
from typing import Any

import numpy as np


TERM_LIMIT = 1.0e-11
PARITY_LIMIT = 1.0e-13
REACTION_LIMIT = 1.0e-11


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest().upper()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def max_abs(value: np.ndarray) -> float:
    return float(np.max(np.abs(np.asarray(value)), initial=0.0))


def global_scaled_difference(left: np.ndarray, right: np.ndarray, *scale_vectors: np.ndarray) -> float:
    scale = max(1.0, max_abs(left), max_abs(right), *(max_abs(v) for v in scale_vectors))
    return max_abs(np.asarray(left) - np.asarray(right)) / scale


def load_run(run_dir: Path) -> tuple[dict[str, Any], list[dict[str, str]], Any]:
    summary = read_json(run_dir / 'summary.json')
    with (run_dir / 'IJNAMG_G1_PATCH_TERMWISE_CLOSURE.csv').open(
        newline='', encoding='utf-8'
    ) as stream:
        lanes = list(csv.DictReader(stream))
    arrays = np.load(run_dir / 'IJNAMG_G1_PATCH_PRIMARY_ARRAYS.npz')
    return summary, lanes, arrays


def adjudicate(run_dir: Path, output_dir: Path) -> int:
    raw, lanes, arrays = load_run(run_dir)
    lane_names = [key.split('__', 1)[1] for key in arrays.files if key.startswith('internal__')]
    zero = np.zeros_like(arrays['internal_returned'])
    internal = sum((arrays[f'internal__{name}'] for name in lane_names), zero.copy())
    volume = sum((arrays[f'volume__{name}'] for name in lane_names), zero.copy())
    boundary = sum((arrays[f'boundary__{name}'] for name in lane_names), zero.copy())
    reconstructed = internal - volume - boundary

    metrics = raw['metrics']
    checks: list[dict[str, Any]] = []

    def add(name: str, value: float, limit: float) -> None:
        checks.append({
            'gate': name,
            'value': f'{value:.17e}',
            'threshold': f'{limit:.17e}',
            'status': 'PASS' if math.isfinite(value) and value <= limit else 'FAIL',
        })

    for name in (
        'element_rhs_replay_parity',
        'global_rhs_replay_parity',
        'global_matrix_replay_parity',
        'candidate_svars_replay_parity',
        'matrix_recomposition',
    ):
        add(name, float(metrics[name]), PARITY_LIMIT)

    for name in ('reaction_boundary_difference', 'ru_residual', 'rp_residual', 'rs_residual'):
        add(name, float(metrics[name]), REACTION_LIMIT if name.startswith('reaction') else TERM_LIMIT)

    add(
        'internal_term_reconstruction_global_scale',
        global_scaled_difference(arrays['internal_returned'], internal),
        TERM_LIMIT,
    )
    add(
        'volume_term_reconstruction_global_scale',
        global_scaled_difference(arrays['volume_returned'], volume),
        TERM_LIMIT,
    )
    add(
        'boundary_term_reconstruction_global_scale',
        global_scaled_difference(arrays['boundary_returned'], boundary),
        TERM_LIMIT,
    )
    add(
        'aggregate_residual_reconstruction_global_constituent_scale',
        global_scaled_difference(
            arrays['residual_full'], reconstructed,
            arrays['internal_returned'], arrays['volume_returned'], arrays['boundary_returned'],
            internal, volume, boundary,
        ),
        TERM_LIMIT,
    )

    lanes_pass = all(row['status'] == 'PASS' for row in lanes)
    checks_pass = all(row['status'] == 'PASS' for row in checks)
    state_pass = raw['state_mutation_count'] == 0
    branch_pass = (
        raw['branch']['branch_crossing_count'] == 0
        and raw['branch']['branch_distance_ratio'] > 10.0
    )
    passed = bool(lanes_pass and checks_pass and state_pass and branch_pass and raw['finite'])

    result = {
        'schema_version': '1.0',
        'study_id': raw['study_id'],
        'run_id': raw['run_id'],
        'process_id': raw['process_id'],
        'classification': 'PATCH_LOCAL_GATES_PASS' if passed else 'PATCH_LOCAL_HARD_STOP',
        'status': 'PASS' if passed else 'FAIL',
        'written_contract_applied': True,
        'raw_executable_status_preserved': raw['status'],
        'termwise_lanes_pass': lanes_pass,
        'registered_checks_pass': checks_pass,
        'state_transaction_pass': state_pass,
        'branch_pass': branch_pass,
        'finite': raw['finite'],
        'diagnostics_not_used_as_hard_gates': {
            'free_residual': metrics['free_residual'],
            'candidate_svars_semantic_difference': metrics['candidate_svars_semantic_difference'],
        },
        'source_hashes': {
            'raw_summary': sha256(run_dir / 'summary.json'),
            'raw_arrays': sha256(run_dir / 'IJNAMG_G1_PATCH_PRIMARY_ARRAYS.npz'),
            'raw_termwise_csv': sha256(run_dir / 'IJNAMG_G1_PATCH_TERMWISE_CLOSURE.csv'),
        },
        'checks': checks,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    run_id = raw['run_id']
    raw_status = raw['status']
    result_status = result['status']
    write_json(output_dir / f'{run_id}_ADJUDICATION.json', result)
    write_csv(output_dir / f'{run_id}_ADJUDICATION.csv', checks)
    lines = [
        f'# {run_id} written-contract adjudication', '',
        f'- Status: **{result_status}**',
        f'- Raw executable status retained: `{raw_status}`',
        '- Scientific rerun: `NO`',
        '- Threshold change: `NO`', '',
        '| Gate | Value | Threshold | Status |', '|---|---:|---:|---|',
    ]
    for row in checks:
        lines.append('| {} | {} | {} | {} |'.format(
            row['gate'], row['value'], row['threshold'], row['status']
        ))
    (output_dir / f'{run_id}_ADJUDICATION.md').write_text(
        '\n'.join(lines) + '\n', encoding='utf-8'
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if passed else 4


def compare(run1: Path, run2: Path, adjudication_dir: Path, output_dir: Path) -> int:
    s1, _, a1 = load_run(run1)
    s2, _, a2 = load_run(run2)
    j1 = read_json(adjudication_dir / 'PROCESS1_ADJUDICATION.json')
    j2 = read_json(adjudication_dir / 'PROCESS2_ADJUDICATION.json')
    keys = sorted(set(a1.files) | set(a2.files))
    rows: list[dict[str, Any]] = []
    for key in keys:
        present = key in a1.files and key in a2.files
        shape_equal = present and a1[key].shape == a2[key].shape
        bitwise = bool(shape_equal and np.array_equal(a1[key], a2[key]))
        difference = 0.0 if bitwise else (
            global_scaled_difference(a1[key], a2[key]) if shape_equal else math.inf
        )
        rows.append({
            'object': key,
            'shape_equal': shape_equal,
            'bitwise_equal': bitwise,
            'scaled_difference': f'{difference:.17e}',
            'threshold': f'{PARITY_LIMIT:.17e}',
            'status': 'PASS' if present and shape_equal and difference <= PARITY_LIMIT else 'FAIL',
        })
    branch_equal = s1['branch'] == s2['branch']
    process_isolated = s1['process_id'] != s2['process_id']
    passed = bool(
        j1['status'] == 'PASS' and j2['status'] == 'PASS'
        and all(row['status'] == 'PASS' for row in rows)
        and all(row['bitwise_equal'] for row in rows)
        and branch_equal and process_isolated
    )
    summary = {
        'schema_version': '1.0',
        'classification': (
            'DONE_COMPLETE_2X2_ASSEMBLED_PATCH_CLOSURE'
            if passed else 'FAIL_FRESH_PROCESS_REPEATABILITY'
        ),
        'status': 'PASS' if passed else 'FAIL',
        'process_ids': [s1['process_id'], s2['process_id']],
        'fresh_process_isolation': process_isolated,
        'branch_fingerprint_equal': branch_equal,
        'all_primary_arrays_bitwise_equal': all(row['bitwise_equal'] for row in rows),
        'array_count': len(rows),
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(output_dir / 'IJNAMG_G1_PATCH_REPEATABILITY.csv', rows)
    write_csv(output_dir / 'IJNAMG_G1_PATCH_PROCESS2_RESULTS.csv', read_json(adjudication_dir / 'PROCESS2_ADJUDICATION.json')['checks'])
    write_json(output_dir / 'IJNAMG_G1_PATCH_REPEATABILITY.json', {'summary': summary, 'objects': rows})
    write_json(output_dir / 'IJNAMG_G1_PATCH_SUMMARY.json', summary)
    summary_status = summary['status']
    summary_classification = summary['classification']
    process_ids = summary['process_ids']
    arrays_equal = summary['all_primary_arrays_bitwise_equal']
    (output_dir / 'IJNAMG_G1_PATCH_REPEATABILITY.md').write_text(
        '\n'.join([
            '# P01-IJNAMG-G1 fresh-process repeatability', '',
            f'- Status: **{summary_status}**',
            f'- Classification: `{summary_classification}`',
            f'- Process IDs: `{process_ids}`',
            f'- All {len(rows)} primary arrays bitwise equal: `{arrays_equal}`',
            f'- Branch fingerprint equal: `{branch_equal}`',
        ]) + '\n', encoding='utf-8'
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if passed else 5


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='command', required=True)
    one = sub.add_parser('run')
    one.add_argument('--run-dir', type=Path, required=True)
    one.add_argument('--output-dir', type=Path, required=True)
    two = sub.add_parser('compare')
    two.add_argument('--run1', type=Path, required=True)
    two.add_argument('--run2', type=Path, required=True)
    two.add_argument('--adjudication-dir', type=Path, required=True)
    two.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'run':
        return adjudicate(args.run_dir, args.output_dir)
    return compare(args.run1, args.run2, args.adjudication_dir, args.output_dir)


if __name__ == '__main__':
    raise SystemExit(main())

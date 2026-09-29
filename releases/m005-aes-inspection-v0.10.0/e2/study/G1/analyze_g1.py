import csv
import json
import math
from pathlib import Path
from run_g1 import ROWS, ROOT, RUNTIME

TIMES = [600.0, 660.0, 690.0, 720.0]

def load(row):
    summary = json.loads((RUNTIME / row / "run_summary.json").read_text())
    assert summary["native_complete"] and summary["extract_exit"] == 0
    rejected = [s for s in summary["sta_rows"] if "U" in s.split()[2]]
    accepted = [float(s.split()[6]) for s in summary["sta_rows"] if "U" not in s.split()[2]]
    assert accepted == TIMES
    assert len(rejected) == (1 if summary["path"] == "P1" else 0)
    data = json.loads((RUNTIME / row / "native_fields.json").read_text())
    observations = {}
    for time in TIMES:
        for field in ("U", "RF"):
            frames = [f for f in data["fields"] if f["field"] == field and
                      f["increment"] > 0 and abs(f["total_time"] - time) <= 1e-6]
            assert len(frames) == 1, (row, time, field, len(frames))
            f = frames[0]
            assert f["components"] == (["U1", "U2"] if field == "U" else ["RF1", "RF2"])
            assert sorted(v["node"] for v in f["values"]) == list(range(1, 10))
            for v in f["values"]:
                assert v["precision"] == "SINGLE_PRECISION"
                for component, value in zip(f["components"], v["data"]):
                    assert math.isfinite(value)
                    observations[(time, field, v["instance"], v["node"], component)] = value
    return summary, observations

loaded = {r[0]: load(r[0]) for r in ROWS}
pairs = [("path_C0_A", "R01", "R03"), ("path_C1_A", "R02", "R04"),
         ("path_C0_B", "R05", "R07"), ("path_C1_B", "R06", "R08"),
         ("repeat_C0_P0", "R01", "R05"), ("repeat_C1_P0", "R02", "R06"),
         ("repeat_C0_P1", "R03", "R07"), ("repeat_C1_P1", "R04", "R08"),
         ("version_P0_A", "R01", "R02"), ("version_P1_A", "R03", "R04"),
         ("version_P0_B", "R05", "R06"), ("version_P1_B", "R07", "R08")]
comparisons = []
components = []
for name, a, b in pairs:
    x, y = loaded[a][1], loaded[b][1]
    assert set(x) == set(y)
    for field, scale, unit in [("U", 2e-5, "m"), ("RF", 2e4, "N")]:
        entries = []
        for key in sorted(x):
            if key[1] != field:
                continue
            difference = abs(x[key] - y[key])
            entries.append(difference)
            components.append({"comparison": name, "time": key[0], "field": field,
                "instance": key[2], "node": key[3], "component": key[4], "a": x[key],
                "b": y[key], "abs_difference": difference, "unit": unit})
        comparisons.append({"comparison": name, "row_a": a, "row_b": b, "field": field,
            "components": len(entries), "exact_numeric_equality": all(v == 0 for v in entries),
            "max_abs_difference": max(entries), "unit": unit, "fixed_scale": scale,
            "max_scaled_difference": max(entries)/scale, "resolution_screen_pass": max(entries)/scale <= 1e-6,
            "scope": "NATIVE_NODAL_SINGLE_PRECISION_ONLY"})
out = ROOT / "results"
out.mkdir(exist_ok=False)
for name, rows in [("comparisons.csv", comparisons), ("component_differences.csv", components)]:
    with (out / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
result = {"runs": 8, "accepted_times": TIMES, "nodes": 9, "fields": ["U1","U2","RF1","RF2"],
    "all_native_complete": True, "precision": "SINGLE_PRECISION",
    "path_contrasts_exact": all(r["exact_numeric_equality"] for r in comparisons if r["comparison"].startswith("path_")),
    "repeat_contrasts_exact": all(r["exact_numeric_equality"] for r in comparisons if r["comparison"].startswith("repeat_")),
    "comparisons": comparisons,
    "not_observed": ["native accepted CAP_REF", "native accepted pressure/saturation", "complete internal trajectories"],
    "unique_mechanism_attribution": "NOT_ESTABLISHED"}
(out / "summary.json").write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))

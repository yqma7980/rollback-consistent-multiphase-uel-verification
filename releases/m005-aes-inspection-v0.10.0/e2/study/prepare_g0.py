"""Copy immutable G0 inputs and inventory dependencies; does not run Abaqus."""
import hashlib
import json
import re
import shutil
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
V = ROOT.parent / "papers_rollback_consistent_multiphase_poromechanics_20260722/paper1_methods/verification"
FILES = {
    "r20_repaired.for": V / "WP08b_r2/src/UEL_TWOPHASE_UPS_WP08b_r2_repaired.for",
    "historical_unsafe.for": V / "WP08b/src/UEL_TWOPHASE_UPS_WP08b_unsafe_cp188A1.for",
    "historical_repaired.for": V / "WP08b/src/UEL_TWOPHASE_UPS_WP08b_repaired_cp189A2.for",
    "cutback.inp": V / "WP08b_r2/inputs/wp08b_cutback_observable.inp",
    "continuous.inp": V / "WP08b_r2/inputs/wp08b_continuous_observable.inp",
    "wp08b_patch_model.inc": V / "WP08b_r2/inputs/wp08b_patch_model.inc",
}

def record(path):
    return {"path": str(path), "bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

if __name__ == "__main__":
    dest = ROOT / "inputs"
    dest.mkdir(exist_ok=False)
    manifest = []
    scans = {}
    for name, source in FILES.items():
        target = dest / name
        shutil.copy2(source, target)
        item = record(target)
        item["source"] = str(source)
        assert item["sha256"] == record(source)["sha256"]
        manifest.append(item)
        if name.endswith(".for"):
            content = target.read_text(errors="strict")
            scans[name] = {
                "includes": re.findall(r"(?im)^\s*INCLUDE\s+'([^']+)'", content),
                "environment_reads": sorted(set(re.findall(
                    r"GET_ENVIRONMENT_VARIABLE\(\s*(?:[1-9]\s*)?'([^']+)'", content))),
                "io_sites": [{"line": i, "text": line} for i, line in enumerate(content.splitlines(), 1)
                             if re.search(r"FILE\s*=|[C-F]:[/\\]", line, re.I)],
            }
            assert set(scans[name]["includes"]) == {"ABA_PARAM.INC"}
    for deck in dest.glob("*.inp"):
        for inc in re.findall(r"(?im)^\*Include,\s*Input=([^\r\n]+)", deck.read_text()):
            assert (dest / inc.strip()).is_file(), inc
    result = {"created_utc": datetime.now(timezone.utc).isoformat(), "files": manifest, "source_scan": scans}
    (ROOT / "G0_INPUT_MANIFEST.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"files": len(manifest), "fortran_sources": len(scans), "inputs": str(dest)}))

import difflib
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
if (ROOT / "FROZEN_MANIFEST.json").exists():
    raise RuntimeError("Already frozen")
files = list((ROOT / "inputs").glob("*")) + [ROOT / "PROTOCOL.md", ROOT / "extract_odb.py",
        ROOT / "run_g1.py", ROOT.parent / "run_g0.py", ROOT.parent / "launch_g0.cmd"]
for p in (ROOT / "inputs").glob("*.for"):
    bad = [(i, s) for i, s in enumerate(p.read_text().splitlines(), 1)
           if len(s) > 72 and s[:1].upper() not in ("C", "*", "!")]
    # The inherited source uses extended lines; only new lines are checked below.
c0 = (ROOT / "inputs/C0_private.for").read_text().splitlines(keepends=True)
c1 = (ROOT / "inputs/C1_host_owned.for").read_text().splitlines(keepends=True)
patch = "".join(difflib.unified_diff(c0, c1, fromfile="C0_private.for", tofile="C1_host_owned.for"))
for line in patch.splitlines():
    if line.startswith("+") and not line.startswith("+++"):
        assert len(line[1:]) <= 72 or line[1:2].upper() in ("C", "*", "!"), line
(ROOT / "ownership_intervention.patch").write_text(patch)
files.append(ROOT / "ownership_intervention.patch")
out = {"frozen_utc": datetime.now(timezone.utc).isoformat(), "files": [
    {"path": str(p), "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]}
(ROOT / "FROZEN_MANIFEST.json").write_text(json.dumps(out, indent=2))
print("G1_FROZEN", len(files))

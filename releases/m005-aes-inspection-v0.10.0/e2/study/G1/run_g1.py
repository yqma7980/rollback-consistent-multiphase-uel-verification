import csv
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from run_g0 import ENV, sha, solver_processes, write_json

RUNTIME = Path("F:/M005_E2_runtime_20260928/G1")
ROWS = [("R01", "C0", "P0", "A"), ("R02", "C1", "P0", "A"),
        ("R03", "C0", "P1", "A"), ("R04", "C1", "P1", "A"),
        ("R05", "C0", "P0", "B"), ("R06", "C1", "P0", "B"),
        ("R07", "C0", "P1", "B"), ("R08", "C1", "P1", "B")]

def invoke(command, work, env, logfile, limit):
    with (work / logfile).open("wb") as log:
        p = subprocess.Popen(command, cwd=work, env=env, stdout=log, stderr=subprocess.STDOUT,
                             creationflags=subprocess.CREATE_NO_WINDOW)
        write_json(work / (logfile + ".pid.json"), {"pid": p.pid, "command": command,
                    "started_utc": datetime.now(timezone.utc).isoformat()})
        try:
            return p.wait(timeout=limit), False
        except subprocess.TimeoutExpired:
            k = subprocess.run(["taskkill.exe", "/PID", str(p.pid), "/T", "/F"],
                               capture_output=True, timeout=30, creationflags=subprocess.CREATE_NO_WINDOW)
            (work / (logfile + ".termination.txt")).write_bytes(k.stdout + k.stderr)
            return p.wait(timeout=30), True

def run(row, version, path, repeat):
    assert not solver_processes(), "Existing solver: halt"
    manifest = json.loads((ROOT / "FROZEN_MANIFEST.json").read_text())
    for item in manifest["files"]:
        assert sha(Path(item["path"])) == item["sha256"], item["path"]
    work = RUNTIME / row
    work.mkdir(parents=True, exist_ok=False)
    for name in ("scratch", "temp", "raw"):
        (work / name).mkdir()
    source = ROOT / "inputs" / ("C0_private.for" if version == "C0" else "C1_host_owned.for")
    for src, dst in [(source, "uel.for"), (ROOT / "inputs" / (path + ".inp"), "model.inp"),
                     (ROOT / "inputs/wp08b_patch_model.inc", "wp08b_patch_model.inc"),
                     (ROOT.parent / "launch_g0.cmd", "launch.cmd"), (ROOT / "extract_odb.py", "extract_odb.py")]:
        shutil.copy2(src, work / dst)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("DBG_", "WP08", "UPS_"))}
    overrides = dict(ENV)
    overrides.update({"DBG_FRONT_PNEWDT": "1" if path == "P1" else "0",
                      "TEMP": str(work / "temp"), "TMP": str(work / "temp"),
                      "DBG_CP188A1_CHECKPOINT_FILE": str(work / "physical_checkpoint.csv"),
                      "DBG_CP184C_SCATTER_COPY_AUDIT_FILE": str(work / "scatter.csv")})
    env.update(overrides)
    config = {"row": row, "version": version, "path": path, "repeat": repeat,
              "started_utc": datetime.now(timezone.utc).isoformat(), "environment": overrides,
              "source_sha256": sha(source), "frozen_manifest_sha256": sha(ROOT / "FROZEN_MANIFEST.json")}
    write_json(work / "run_config.json", config)
    print("START", row, version, path, repeat, flush=True)
    start = time.monotonic()
    rc, timeout = invoke(["cmd.exe", "/d", "/c", "launch.cmd"], work, env, "launcher.log", 600)
    sta = (work / "e2g0.sta").read_text(errors="replace") if (work / "e2g0.sta").exists() else ""
    complete = rc == 0 and not timeout and "THE ANALYSIS HAS COMPLETED SUCCESSFULLY" in sta
    summary = {"row": row, "version": version, "path": path, "repeat": repeat, "exit_code": rc,
               "timeout": timeout, "native_complete": complete, "solve_wall_seconds": time.monotonic()-start,
               "sta_rows": [s for s in sta.splitlines() if re.match(r"^\s*\d+\s+\d+\s+", s)]}
    if complete:
        # Reader only: no numerical solve, no mutation of the ODB.
        (work / "extract.cmd").write_text('@echo off\ncall "C:\\Program Files\\SIMULIA\\Commands\\abaqus.bat" python extract_odb.py e2g0.odb native_fields.json\nexit /b %ERRORLEVEL%\n', encoding="ascii")
        erc, eto = invoke(["cmd.exe", "/d", "/c", "extract.cmd"], work, env, "extract.log", 120)
        summary.update({"extract_exit": erc, "extract_timeout": eto,
                        "native_fields_available": (work / "native_fields.json").is_file()})
    summary["finished_utc"] = datetime.now(timezone.utc).isoformat()
    summary["remaining_solver_processes"] = solver_processes()
    write_json(work / "run_summary.json", summary)
    with (work / "output_manifest.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["path", "bytes", "sha256"])
        writer.writeheader()
        for p in sorted(work.rglob("*")):
            if p.is_file() and p.name != "output_manifest.csv":
                writer.writerow({"path": p.relative_to(work).as_posix(), "bytes": p.stat().st_size, "sha256": sha(p)})
    print(json.dumps(summary), flush=True)
    if not complete or summary.get("extract_exit") != 0 or summary.get("remaining_solver_processes"):
        raise RuntimeError("Technical admission failed; no automatic continuation")

if __name__ == "__main__":
    for row in ROWS:
        run(*row)

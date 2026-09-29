"""Bounded sequential G0 launcher. No automatic retry, no global process kill."""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUNTIME = Path("F:/M005_E2_runtime_20260928")
ROWS = {"D01": ("r20_repaired.for", "datacheck"), "S01": ("r20_repaired.for", "solve"),
        "D02": ("historical_unsafe.for", "datacheck"), "S02": ("historical_unsafe.for", "solve")}
ENV = {
    "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "ABAQUS_CPUS": "1",
    "DBG_R1B_PEQ_CAPREF_RAMP": "1", "DBG_CAPRAMP_MODE": "probe",
    "DBG_CAPRAMP_LAMBDA": "1.0E-4", "DBG_CAPRAMP_FORCE_SCALE": "1.0",
    "DBG_CAPRAMP_TANGENT_SCALE": "0.75", "DBG_CAPRAMP_FORCE_SIGN": "1.0",
    "DBG_CP179B2_TAN_RAMP": "0", "DBG_CAPRAMP_STATE_SEED": "1",
    "DBG_CAPRAMP_STATE_SEED_FORCE": "0", "DBG_FIELD_CAPACITY_REG": "1",
    "DBG_FIELD_CAPACITY_ETA": "1.0E-6", "DBG_FIELD_ANCHOR_REG": "1",
    "DBG_FIELD_ANCHOR_ETA": "3.0E-7", "DBG_MOBILITY_CONTINUITY": "1",
    "DBG_MOBILITY_MIN_KINC": "999999", "DBG_AUDIT_MODE": "off", "DBG_LOC_ACTIVE": "0",
    "DBG_CP169_CASE_ID": "20804", "DBG_CP170_CASE_ID": "20804",
    "DBG_CP188A1_BENCHMARK_MODE": "0", "DBG_FRONT_PNEWDT": "1",
    "DBG_FRONT_PNEWDT_TARGET": "0.5", "DBG_FRONT_PNEWDT_QN_TOL": "1.0E-12",
    "DBG_FRONT_PNEWDT_GTOT_TOL": "1.0E-12", "DBG_FRONT_PNEWDT_MIN": "0.5",
    "DBG_FRONT_PNEWDT_MIN_DTIME": "30.0", "DBG_FRONT_PNEWDT_MIN_KINC": "1",
}

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()

def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2), encoding="utf-8")

def solver_processes():
    script = ("@(Get-CimInstance Win32_Process | Where-Object { $_.Name -match "
              "'^(standard|pre|SMASimUtility|ABQcaeK|SMAEqsDirSolver|explicit)(\\.exe)?$' } "
              "| Select-Object ProcessId,ParentProcessId,Name) | ConvertTo-Json -Compress")
    p = subprocess.run(["powershell.exe", "-NoProfile", "-Command", script],
                       capture_output=True, text=True, timeout=30,
                       creationflags=subprocess.CREATE_NO_WINDOW, check=True)
    return json.loads(p.stdout) if p.stdout.strip() else []

def run(row):
    if solver_processes():
        raise RuntimeError("Existing solver process: no launch permitted")
    source, phase = ROWS[row]
    if phase == "solve":
        dep = RUNTIME / row.replace("S", "D") / "run_summary.json"
        assert dep.is_file() and json.loads(dep.read_text())["classification"] == "DATACHECK_COMPLETE"
    manifest = json.loads((ROOT / "G0_INPUT_MANIFEST.json").read_text())
    for item in manifest["files"]:
        assert sha(Path(item["path"])) == item["sha256"], item["path"]
    work = RUNTIME / row
    work.mkdir(parents=True, exist_ok=False)
    for name in ["scratch", "temp", "raw"]:
        (work / name).mkdir()
    for src, dst in [(ROOT / "inputs" / source, "uel.for"),
                     (ROOT / "inputs/cutback.inp", "model.inp"),
                     (ROOT / "inputs/wp08b_patch_model.inc", "wp08b_patch_model.inc"),
                     (ROOT / "launch_g0.cmd", "launch.cmd")]:
        shutil.copy2(src, work / dst)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("DBG_", "WP08", "UPS_"))}
    overrides = dict(ENV)
    overrides.update({"TEMP": str(work / "temp"), "TMP": str(work / "temp"),
                      "DBG_CP188A1_CHECKPOINT_FILE": str(work / "physical_checkpoint.csv"),
                      "DBG_CP184C_SCATTER_COPY_AUDIT_FILE": str(work / "scatter.csv")})
    env.update(overrides)
    config = {"row": row, "source": source, "phase": phase, "timeout_seconds": 600,
              "started_utc": datetime.now(timezone.utc).isoformat(), "environment": overrides,
              "input_hashes": {p.name: sha(p) for p in work.iterdir() if p.is_file()},
              "protocol_sha256": sha(ROOT / "G0_PROTOCOL.md"), "runner_sha256": sha(Path(__file__))}
    write_json(work / "run_config.json", config)
    command = [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/c", "launch.cmd"]
    if phase == "datacheck":
        command.append("datacheck")
    start = time.monotonic()
    timed_out = False
    with (work / "launcher.log").open("wb") as log:
        p = subprocess.Popen(command, cwd=work, env=env, stdout=log, stderr=subprocess.STDOUT,
                             creationflags=subprocess.CREATE_NO_WINDOW)
        write_json(work / "owned_process.json", {"pid": p.pid, "command": command,
                                                "started_utc": config["started_utc"], "cwd": str(work)})
        try:
            rc = p.wait(timeout=600)
        except subprocess.TimeoutExpired:
            timed_out = True
            # cmd remains the waiting ancestor of this interactive solver invocation.
            kill = subprocess.run(["taskkill.exe", "/PID", str(p.pid), "/T", "/F"],
                                  capture_output=True, timeout=30, creationflags=subprocess.CREATE_NO_WINDOW)
            (work / "owned_tree_termination.log").write_bytes(kill.stdout + kill.stderr)
            rc = p.wait(timeout=30)
    texts = {}
    for name in ["abaqus_console.log", "e2g0.dat", "e2g0.msg", "e2g0.sta"]:
        path = work / name
        texts[name] = path.read_text(errors="replace") if path.exists() else ""
    all_text = "\n".join(texts.values())
    if timed_out:
        classification = "BLOCKED_RUNTIME_OR_LICENSE_TIMEOUT"
    elif rc != 0:
        classification = "TECHNICAL_OR_SOLVER_ERROR"
    elif phase == "datacheck" and re.search(r"THE ANALYSIS HAS BEEN COMPLETED|datacheck.*completed|Abaqus JOB e2g0 COMPLETED", all_text, re.I):
        classification = "DATACHECK_COMPLETE"
    elif phase == "solve" and "THE ANALYSIS HAS COMPLETED SUCCESSFULLY" in all_text:
        classification = "NATIVE_SOLVE_COMPLETE"
    else:
        classification = "INCONCLUSIVE_COMPLETION"
    summary = {"row": row, "classification": classification, "exit_code": rc, "timed_out": timed_out,
               "elapsed_seconds": time.monotonic() - start, "finished_utc": datetime.now(timezone.utc).isoformat(),
               "sta_rows": [s for s in texts["e2g0.sta"].splitlines() if re.match(r"^\s*\d+\s+\d+\s+", s)],
               "remaining_solver_processes": solver_processes()}
    write_json(work / "run_summary.json", summary)
    with (work / "output_manifest.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["path", "bytes", "sha256"])
        writer.writeheader()
        for path in sorted(work.rglob("*")):
            if path.is_file() and path.name != "output_manifest.csv":
                writer.writerow({"path": path.relative_to(work).as_posix(), "bytes": path.stat().st_size, "sha256": sha(path)})
    print(json.dumps(summary, indent=2), flush=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("row", choices=ROWS)
    run(parser.parse_args().row)

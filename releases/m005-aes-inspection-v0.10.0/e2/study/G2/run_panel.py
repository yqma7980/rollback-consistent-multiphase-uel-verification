import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "G1"))
from run_g1 import invoke
V = ROOT.parent.parent / "papers_rollback_consistent_multiphase_poromechanics_20260722/paper1_methods/verification/WP10/I5/src"
WORK = Path("F:/M005_E2_runtime_20260928/G2")
ENV = {"OMP_NUM_THREADS":"1", "MKL_NUM_THREADS":"1", "ABAQUS_CPUS":"1", "DBG_AUDIT_MODE":"off",
       "DBG_MECH_RHS_SIGN":"-1", "DBG_R1B_PEQ_CAPREF":"1", "DBG_R1B_PEQ_CAPREF_RAMP":"1",
       "DBG_CAPRAMP_MODE":"constant", "DBG_CAPRAMP_LAMBDA":"1.0", "DBG_CAPRAMP_STATE_SEED":"1",
       "DBG_CAPRAMP_STATE_SEED_FORCE":"0", "DBG_CAPRAMP_FORCE_SCALE":"1.0", "DBG_CAPRAMP_TANGENT_SCALE":"0.75",
       "DBG_CAPRAMP_FORCE_SIGN":"1.0", "DBG_CP179B2_TAN_RAMP":"0", "DBG_MOBILITY_CONTINUITY":"1",
       "DBG_MOBILITY_MIN_KINC":"999999", "DBG_CP188A1_BENCHMARK_MODE":"0"}
for k in ["FIELD_CAPACITY_REG","P_CAPACITY_REG","S_CAPACITY_REG","FIELD_ANCHOR_REG","P_ANCHOR_REG",
          "S_ANCHOR_REG","REG_P_DIAG","REG_S_DIAG","CAPRAMP_WELLB_FORCE_REG","PC_SLOPE_CAP_REG",
          "CAPRAMP_SN_JUMP_FILTER","CAPRAMP_PC_FRONT_REG","CAPRAMP_FRONT_JUMP_REG","CAPRAMP_FRONT_TFILTER",
          "CAPRAMP_FRONT_RU_REG","CAPRAMP_INVALID_MASK","FRONT_PNEWDT","MOBILITY_SPLIT_MODE",
          "MOBILITY_SAFE_OLD_INPUTS","STATE_CSV","LOC_ACTIVE","RAW_SN_JUMP_REG","SN_BOUNDS"]:
    ENV["DBG_"+k] = "0"

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

WORK.mkdir(parents=True,exist_ok=False)
sources = [(V/"UEL_TWOPHASE_UPS_WP10I5_integratedDirectionalVerification.for", "uel.for"),
           (V/"ABA_PARAM.INC", "ABA_PARAM.INC"), (ROOT/"panel.f90", "panel.f90"), (ROOT/"build.cmd", "build.cmd")]
for p,name in sources:
    shutil.copy2(p,WORK/name)
env = {k:v for k,v in os.environ.items() if not k.upper().startswith(("DBG_","WP08","UPS_"))}
env.update(ENV)
(WORK/"temp").mkdir();env["TEMP"]=env["TMP"]=str(WORK/"temp")
manifest = {"frozen_utc":datetime.now(timezone.utc).isoformat(),"environment":ENV,"files":[
    {"source":str(p),"copied":str(WORK/name),"bytes":p.stat().st_size,"sha256":sha(p)} for p,name in sources],
    "protocol_sha256":sha(ROOT/"PROTOCOL.md"),"diagnostics_sha256":sha(ROOT/"diagnostics.py"),
    "driver_runner_sha256":sha(Path(__file__)),"host_gate":"G1_INELIGIBLE_NOT_USED_AS_SCIENTIFIC_EVIDENCE"}
(WORK/"frozen_manifest.json").write_text(json.dumps(manifest,indent=2))
rc,timeout=invoke(["cmd.exe","/d","/c","build.cmd"],WORK,env,"build_launcher.log",120)
assert rc==0 and not timeout, "Compilation failed; budget stop"
manifest["exe_sha256"]=sha(WORK/"panel.exe")
(WORK/"build_identity.json").write_text(json.dumps(manifest,indent=2))
for repeat in ["A","B"]:
    rc,timeout=invoke([str(WORK/"panel.exe"),f"panel_{repeat}.csv"],WORK,env,f"run_{repeat}.log",120)
    print("PANEL",repeat,"EXIT",rc,"TIMEOUT",timeout,flush=True)
    assert rc==0 and not timeout, "Panel failed; no automatic retry"
for suffix in ["", ".replay.csv", ".context.csv", ".matrix.csv"]:
    assert (WORK/("panel_A.csv"+suffix)).read_bytes()==(WORK/("panel_B.csv"+suffix)).read_bytes(), "Repeat mismatch"
result={"execution":"COMPLETE","independent_processes":2,"byte_equal_outputs":True,
        "not_a_host_solve":True,"ended_utc":datetime.now(timezone.utc).isoformat()}
(WORK/"run_summary.json").write_text(json.dumps(result,indent=2))
print(json.dumps(result))

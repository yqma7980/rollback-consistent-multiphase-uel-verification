from pathlib import Path
import shutil,json,hashlib
ROOT=Path(__file__).resolve().parent
E3=ROOT.parent/'M005_E3_HOST_CAUSAL_AUDIT_20260928'
OUT=ROOT/'run_context/inputs';OUT.mkdir(parents=True,exist_ok=False)
s=(E3/'run_context/inputs/C0_private.for').read_text()
a="      LOGICAL OPENED\n      SAVE OPENED\n      DATA OPENED /.FALSE./\n      IF (.NOT.OPENED) THEN\n         OPEN(NEWUNIT=EU,FILE='e3_trace.csv',STATUS='NEW')"
b="""      CHARACTER*512 E3PATH
      LOGICAL OPENED
      SAVE OPENED
      DATA OPENED /.FALSE./
      IF (.NOT.OPENED) THEN
         CALL GET_ENVIRONMENT_VARIABLE('DBG_E3_TRACE_PATH',E3PATH)
         IF (LEN_TRIM(E3PATH).EQ.0) STOP 93
         OPEN(NEWUNIT=EU,FILE=TRIM(E3PATH),STATUS='NEW')"""
assert s.count(a)==1
(OUT/'C0_private.for').write_text(s.replace(a,b),encoding='ascii')
for name in ['P0.inp','P1.inp','wp08b_patch_model.inc']:
    shutil.copy2(E3/'run_context/inputs'/name,OUT/name)
shutil.copy2(E3/'launch_g0.cmd',ROOT/'launch_g0.cmd')
shutil.copy2(E3/'run_context/extract_odb.py',ROOT/'run_context/extract_odb.py')
files=list(OUT.iterdir())+[ROOT/n for n in ['PROTOCOL.md','prepare.py','run.py','launch_g0.cmd','run_context/extract_odb.py']]
data={'files':[{'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]}
(ROOT/'FROZEN_MANIFEST.json').write_text(json.dumps(data,indent=2))
shutil.copy2(ROOT/'FROZEN_MANIFEST.json',ROOT/'run_context/FROZEN_MANIFEST.json')
print('E3B frozen; TWO runs maximum')

from pathlib import Path
import hashlib, json, shutil, difflib

ROOT = Path(__file__).resolve().parent
E2 = ROOT.parent / 'M005_E2_EXECUTION_20260928'
OUT = ROOT / 'run_context/inputs'
OUT.mkdir(parents=True,exist_ok=True)
assert not list(OUT.iterdir()), 'Do not overwrite prepared inputs'
src = E2 / 'G1/inputs/C0_private.for'
assert hashlib.sha256(src.read_bytes()).hexdigest() == 'c94423558ac0efa605399db3bcc19d7e08529bab92895d764116451311f4e004'
old = src.read_text()
new = old

def replace(a, b):
    global new
    assert new.count(a) == 1, (a, new.count(a))
    new = new.replace(a, b)

replace('      DEBUG_UEL = 0', '''      CALL E3_ENTRY(KSTEP,KINC,JELEM,LFLAGS(3),TIME,DTIME,
     1 NDOFEL,U,DU,NSVARS,SVARS)
      DEBUG_UEL = 0''')
replace('         IF (CAP_REF_INIT(JELEM,IGP) .NE. 1) THEN', '''         IF (CAP_REF_INIT(JELEM,IGP) .EQ. 1) THEN
            CALL E3_CACHE(0,IGP,1,CAP_REF_EGP(JELEM,IGP),
     1       CAP_REF_OLD,CAP_REF_FLAG,PW_OLD,PEQ_OLD,
     2       SIGEFF_OLD,PEQ_GP,PW_GP)
         ELSE
            CALL E3_CACHE(0,IGP,0,0.0D0,
     1       CAP_REF_OLD,CAP_REF_FLAG,PW_OLD,PEQ_OLD,
     2       SIGEFF_OLD,PEQ_GP,PW_GP)
         ENDIF
         IF (CAP_REF_INIT(JELEM,IGP) .NE. 1) THEN''')
replace('\n         PEQ_REF = CAP_REF_EGP(JELEM,IGP)', '''
         CALL E3_CACHE(1,IGP,CAP_REF_INIT(JELEM,IGP),
     1    CAP_REF_EGP(JELEM,IGP),CAP_REF_OLD,CAP_REF_FLAG,
     2    PW_OLD,PEQ_OLD,SIGEFF_OLD,PEQ_GP,PW_GP)
         PEQ_REF = CAP_REF_EGP(JELEM,IGP)''')
replace('\n            PEQ_RAMP_LAMBDA = 1.0D0\n', '''
            CALL E3_CACHE(2,IGP,CAP_REF_INIT(JELEM,IGP),
     1       CAP_REF_EGP(JELEM,IGP),CAP_REF_OLD,CAP_REF_FLAG,
     2       PW_OLD,PEQ_OLD,SIGEFF_OLD,PEQ_GP,PW_GP)
            PEQ_RAMP_LAMBDA = 1.0D0
''')
pos = new.index('      RETURN\n      END')
new = new[:pos] + '''      CALL E3_EXIT(NDOFEL,NSVARS,RHS,AMATRX,SVARS,PNEWDT)
''' + new[pos:]
new += '\n' + (ROOT / 'observer.for').read_text()
(OUT / 'C0_private.for').write_text(new, encoding='ascii')
(ROOT / 'observer_only.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile=str(src),tofile='C0_instrumented.for')),encoding='ascii')
for name in ['P0.inp','P1.inp','wp08b_patch_model.inc']:
    shutil.copy2(E2 / 'G1B/inputs' / name, OUT / name)
shutil.copy2(E2 / 'G1/extract_odb.py', ROOT / 'run_context/extract_odb.py')
shutil.copy2(E2 / 'launch_g0.cmd', ROOT / 'launch_g0.cmd')
files = list(OUT.iterdir()) + [ROOT / n for n in ['PROTOCOL.md','observer.for','prepare.py','run.py','run_context/extract_odb.py','launch_g0.cmd']]
(ROOT/'FROZEN_MANIFEST.json').write_text(json.dumps({'files':[{'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]},indent=2))
shutil.copy2(ROOT/'FROZEN_MANIFEST.json',ROOT/'run_context/FROZEN_MANIFEST.json')
print('Prepared read-only observer and frozen inputs:', ROOT)

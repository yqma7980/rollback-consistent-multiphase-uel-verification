import sys, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
E2=ROOT.parent/'M005_E2_EXECUTION_20260928'
sys.path.insert(0,str(E2/'G1'))
import run_g1 as host

host.ROOT=ROOT/'run_context'
host.RUNTIME=Path('F:/M005_E3_runtime_20260928')
host.ENV=dict(host.ENV)
host.ENV.update({'DBG_R1B_PEQ_CAPREF':'1','DBG_CAPRAMP_AUDIT':'1',
 'DBG_CAPRAMP_AUDIT_MIN_KSTEP':'3','DBG_CAPRAMP_AUDIT_MAX_COUNT':'256',
 'DBG_CAPRAMP_AUDIT_FORCE_ONLY':'0'})
# Retain the already bounded runner; the context layout preserves its paths.
if __name__=='__main__':
    for row in [('R01','C0','P0','A'),('R02','C0','P1','A'),
                ('R03','C0','P0','B'),('R04','C0','P1','B')]:
        host.run(*row)

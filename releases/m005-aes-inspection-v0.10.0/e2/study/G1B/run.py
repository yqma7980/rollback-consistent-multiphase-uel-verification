import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'G1'))
import run_g1 as host

host.ROOT = ROOT
host.RUNTIME = Path('F:/M005_E2_runtime_20260928/G1B')
host.ENV = dict(host.ENV)
host.ENV.update({'DBG_R1B_PEQ_CAPREF':'1',
    'DBG_CAPRAMP_AUDIT_MIN_KSTEP':'3', 'DBG_CAPRAMP_AUDIT_MAX_COUNT':'256',
    'DBG_CAPRAMP_AUDIT_FORCE_ONLY':'0'})

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', choices=['short','formal'])
    args = parser.parse_args()
    if args.phase == 'short':
        host.ENV['DBG_CAPRAMP_AUDIT'] = '0'
        for row in [('S01','C0','P1','CHECK'),('S02','C1','P1','CHECK')]:
            host.run(*row)
    else:
        import json
        for row in ['S01','S02']:
            result = json.loads((host.RUNTIME/row/'run_summary.json').read_text())
            assert result['native_complete'] and result['extract_exit'] == 0
        host.ENV['DBG_CAPRAMP_AUDIT'] = '1'
        for row in host.ROWS:
            host.run(*row)

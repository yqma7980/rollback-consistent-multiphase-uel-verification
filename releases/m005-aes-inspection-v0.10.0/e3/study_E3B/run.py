import sys,json,csv
from pathlib import Path
ROOT=Path(__file__).resolve().parent
E2=ROOT.parent/'M005_E2_EXECUTION_20260928'
sys.path.insert(0,str(E2/'G1'))
import run_g1 as host
host.ROOT=ROOT/'run_context';host.RUNTIME=Path('F:/M005_E3B_runtime_20260928')
host.ENV=dict(host.ENV)
host.ENV.update({'DBG_R1B_PEQ_CAPREF':'1','DBG_CAPRAMP_AUDIT':'1',
 'DBG_CAPRAMP_AUDIT_MIN_KSTEP':'3','DBG_CAPRAMP_AUDIT_MAX_COUNT':'256',
 'DBG_CAPRAMP_AUDIT_FORCE_ONLY':'0'})
if __name__=='__main__':
    for r in [('R01','C0','P0','A'),('R02','C0','P1','A')]:
        host.ENV['DBG_E3_TRACE_PATH']=str(host.RUNTIME/r[0]/'e3_trace.csv')
        host.run(*r)
        p=host.RUNTIME/r[0]/'e3_trace.csv'
        assert p.is_file() and p.stat().st_size>1000, 'Missing trace: STOP'
        counts={}
        with p.open(newline='') as f:
            for line in csv.reader(f):counts[line[0]]=counts.get(line[0],0)+1
        n=counts['ENTRY']
        assert counts['EXIT']==n and counts['SVIN']==192*n and counts['SVOUT']==192*n
        assert counts['RHS']==16*n and counts['J']==256*n and counts['CACHE']==12*n
        (p.parent/'trace_admission.json').write_text(json.dumps(counts,indent=2))
        print('COMPLETE TRACE ADMITTED',r[0],n,flush=True)

import csv
import json
import re
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent/'G1'))
import run_g1
run_g1.ROOT = ROOT
run_g1.RUNTIME = Path('F:/M005_E2_runtime_20260928/G1B')
state = runpy.run_path(str(ROOT.parent/'G1'/'analyze_g1.py'))
loaded=state['loaded'];out=ROOT/'results'
audits=[]
number=r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[ED][+-]?\d+)?'
for row in run_g1.ROWS:
    work=run_g1.RUNTIME/row[0]
    config=json.loads((work/'run_config.json').read_text())
    assert config['environment']['DBG_R1B_PEQ_CAPREF']=='1'
    assert config['environment']['DBG_R1B_PEQ_CAPREF_RAMP']=='1'
    text=(work/'abaqus_console.log').read_text(errors='replace')
    blocks=[]
    for part in text.split('CAPRAMP_AUDIT JELEM IGP = ')[1:]:
        def nums(key):
            after=part.split(key+' = ',1)[1]
            # Fortran list-directed records can continue on subsequent lines.
            content=after.split('CAPRAMP_',1)[0]
            return [float(v.replace('D','E')) for v in re.findall(number,content)]
        key=[int(v) for v in re.findall(r'\d+',part.splitlines()[0])]
        ref=nums('CAPRAMP_AUDIT CAP_REF PEQCAP PEQUSE')
        force=nums('CAPRAMP_AUDIT PEQ_FORCE_USE')
        blocks.append({'row':row[0],'element':key[0],'gp':key[1],
            'reference':ref[0],'peqcap':ref[1],'pequse':ref[2],'force':force[0]})
    assert blocks and any(abs(b['force'])>0 for b in blocks), row
    audits.extend(blocks)
with (out/'runtime_activation.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(audits[0]));w.writeheader();w.writerows(audits)
observer=[]
for short,formal in [('S01','R03'),('S02','R04')]:
    a=state['load'](short)[1];b=loaded[formal][1]
    assert set(a)==set(b)
    for field in ['U','RF']:
        diff=max(abs(a[k]-b[k]) for k in a if k[1]==field)
        observer.append({'short':short,'formal':formal,'field':field,'max_abs_difference':diff})
proof={'runtime_branch_activation':True,'observer_comparisons':observer,
    'observer_observed_fields_exact':all(v['max_abs_difference']==0 for v in observer),
    'records_per_run':{r[0]:sum(a['row']==r[0] for a in audits) for r in run_g1.ROWS},
    'reference_range_by_run':{r[0]:[min(a['reference'] for a in audits if a['row']==r[0]),
                                  max(a['reference'] for a in audits if a['row']==r[0])] for r in run_g1.ROWS},
    'full_accepted_state_observation':False,
    'two_short_checks':2,'formal_runs':8,
    'attribution':'No rejection-induced residual contamination is established by a cross-version difference alone.'}
(out/'admission_and_observer.json').write_text(json.dumps(proof,indent=2))
print(json.dumps(proof,indent=2))

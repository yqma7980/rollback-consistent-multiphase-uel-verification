"""Read-only numerical post-processing; no UEL invocation."""
import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
from diagnostics import conventional, structured, metric, WINDOW

ROOT = Path(__file__).resolve().parent
WORK = Path('F:/M005_E2_runtime_20260928/G2')
OUT = ROOT / 'results'
OUT.mkdir(exist_ok=False)
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(values):
    return hashlib.sha256(json.dumps(values,separators=(',',':')).encode()).hexdigest()
def read(name):
    with (WORK/name).open() as f:
        return list(csv.DictReader(f))
def save(name, data):
    (OUT/name).write_text(json.dumps(data,indent=2))
def table(name, data):
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)

frozen=json.loads((WORK/'frozen_manifest.json').read_text())
assert frozen['diagnostics_sha256']==sha(ROOT/'diagnostics.py')
for item in frozen['files']:
    assert sha(Path(item['copied']))==item['sha256']
for suffix in ['', '.replay.csv','.context.csv','.matrix.csv']:
    assert sha(WORK/('panel_A.csv'+suffix))==sha(WORK/('panel_B.csv'+suffix))
raw=read('panel_A.csv'); context=read('panel_A.csv.context.csv')
matrices=read('panel_A.csv.matrix.csv'); replay=read('panel_A.csv.replay.csv')
assert len(raw)==2*7*11*12 and len(context)==2*7*192 and len(matrices)==2*7*256
assert all(math.isfinite(float(r[k])) for r in raw for k in ['h','fd_raw','fd_matched','kv','base_rhs'])
rp={int(r['state']):all(float(r[k])==0 for k in ['rhs_maxabs','matrix_maxabs','candidate_maxabs']) for r in replay}
records=[]; mapping=[]; metrics=[]; decisions=[]; matrix_audit=[]
for s in [1,2]:
    for c in range(1,8):
        opaque=digest(['E2-record',s,c])[:16]
        ctx=sorted([r for r in context if int(r['state'])==s and int(r['scenario'])==c], key=lambda r:int(r['slot']))
        hs={k:digest([float(r[k]) for r in ctx]) for k in ['base','plus','minus']}
        # Fixed input construction is interior to saturation clamps across the
        # panel. This is a source-based branch screen, not a host branch trace.
        meta={'source':sha(WORK/'uel.for'), 'state_base':hs['base'],
              'state_plus':hs['plus'],'state_minus':hs['minus'],
              'smooth_interior':True,'replay_exact':rp[s],
              'supplied_object':'returned' if c in [4,7] else 'physical',
              'requested_object':'physical','declared_correction_applied':c==7,
              'branch_evidence':'fixed source/input interior screen; no full dynamic branch trace'}
        if c==6:
            for k in ['source','state_base','state_plus','state_minus']:
                meta[k]=None
        channels=[]
        for d in [1,2]:
            rs=[r for r in raw if int(r['state'])==s and int(r['scenario'])==c and int(r['channel'])==d]
            levels=[]
            for h in sorted({float(r['h']) for r in rs},reverse=True):
                rows=sorted([r for r in rs if float(r['h'])==h],key=lambda r:int(r['component']))
                value={'h':h,'raw':[float(r['fd_raw']) for r in rows],
                       'matched':[float(r['fd_matched']) for r in rows], 'kv':[float(r['kv']) for r in rows]}
                levels.append(value)
                for kind in ['raw','matched']:
                    metrics.append({'record_id':opaque,'state':s,'scenario':c,'channel':d,'h':h,
                        'probe':kind,**metric(value[kind],value['kv'])})
            channels.append({'channel':d,'levels':levels})
        record={'record_id':opaque,'metadata':meta,'channels':channels}
        records.append(record)
        mapping.append({'record_id':opaque,'state':s,'scenario':c})
        mm=[r for r in matrices if int(r['state'])==s and int(r['scenario'])==c]
        matrix_audit.append({'state':s,'scenario':c,
            'returned_minus_physical_max':max(abs(float(r['returned'])-float(r['physical'])) for r in mm),
            'supplied_minus_physical_max':max(abs(float(r['supplied'])-float(r['physical'])) for r in mm)})
save('evaluator_payloads.json',records)
for record in records:
    a=conventional(record);b=structured(record)
    decisions.append({'record_id':record['record_id'],'conventional':a,'structured':b,'identical':a==b})
save('decisions_label_isolated.json',decisions)
# Reference labels joined only after both outputs have been serialized.
references={1:('ADMITTED','CONSISTENT_IN_TESTED_DIRECTIONS'),
    2:('ADMITTED','MISMATCH_OR_UNRESOLVED'),
    3:('CONTEXT_MISMATCH_REEVALUATE','CONSISTENT_IN_TESTED_DIRECTIONS'),
    4:('MATRIX_OBJECT_MISMATCH','NOT_ADMISSIBLE'),
    5:('CONTEXT_MISMATCH_REEVALUATE','MISMATCH_OR_UNRESOLVED'),
    6:('INSUFFICIENT_PROVENANCE','NOT_ADMISSIBLE'),
    7:('ADMITTED','CONSISTENT_IN_TESTED_DIRECTIONS')}
joined=[]
for m,d in zip(mapping,decisions):
    a=d['conventional'];ref=references[m['scenario']]
    joined.append({**m,**a,'arms_identical':d['identical'],
        'design_reference_concordant':(a['admission'],a['matched_derivative'])==ref})
table('decisions.csv',joined);table('directional_metrics.csv',metrics);table('matrix_audit.csv',matrix_audit)
save('design_reference_mapping.json',mapping)
summary={'implementation_count':1,'existing_state_count':2,'controlled_conditions':7,'records':14,
    'new_historical_defects':0,'new_independent_implementations':0,
    'fresh_driver_processes':2,'all_four_outputs_byte_identical':True,
    'replay':replay,'diagnostic_decisions_identical':sum(r['arms_identical'] for r in joined),
    'design_reference_concordance':sum(r['design_reference_concordant'] for r in joined),
    'not_independent_external_validation':True,'not_full_jacobian_coverage':True,
    'input_hashes':{p.name:sha(p) for p in WORK.glob('panel_A.csv*')},'decisions':joined}
save('summary.json',summary)
print(json.dumps(summary,indent=2))

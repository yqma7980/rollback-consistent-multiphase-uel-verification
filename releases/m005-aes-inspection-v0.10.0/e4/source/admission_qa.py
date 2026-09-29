"""Fail-closed completeness/finiteness gate, additional to frozen v1 summaries."""
import copy,json
import numpy as np
from host_runs import ROOT,RUNTIME,sha,write
from native_analysis import fields,expected

def validate(frames,heldout,builtin):
    required=set(expected(heldout));seen=[]
    ips={(e,ip) for e in range(1,3 if heldout else 2) for ip in range(1,9)}
    nodes=set(range(1,13 if heldout else 9))
    for fr in frames:
        assert np.isfinite(float(fr['time'])),'Nonfinite time'
        if fr['time']==0:continue
        k=(fr['step'],fr['time']);seen.append(k)
        assert k in required,'Unexpected time'
        f=fr['fields']
        for key in ['S','E','U','RF']+(['PEEQ'] if builtin else ['SDV'+str(i) for i in range(1,8)]):
            assert key in f,'Missing field '+key
            rows=f[key];where=[r['node'] if key in ['U','RF'] else (r['element'],r['ip']) for r in rows]
            wanted=nodes if key in ['U','RF'] else ips
            assert len(where)==len(wanted) and set(where)==wanted,'Missing/duplicate output locations '+key
            for r in rows:
                v=np.asarray(r['data'],dtype=float)
                n=3 if key in ['U','RF'] else 6 if key in ['S','E'] else 1
                assert v.size==n and np.isfinite(v).all(),'Nonfinite/malformed field '+key
    assert len(seen)==len(required) and set(seen)==required,'Missing/duplicate accepted frames'
    return {'accepted_frames':len(seen),'integration_points_per_frame':len(ips),'nodes':len(nodes)}

def run():
    records=[];hashes={};excluded=[]
    for p in sorted(RUNTIME.glob('*/summary.json')):
        s=json.loads(p.read_text());name=p.parent.name
        if not s['native_complete']:
            excluded.append({'run':name,'reason':'native_input_or_execution_failure'});continue
        conf=json.loads((p.parent/'run_config.json').read_text())
        v=validate(fields(name),conf['deck'].startswith('H_'),conf['builtin'])
        file=p.parent/('native_fields_v2.json' if name=='S01R' else 'native_fields_v3.json' if name=='S02' else 'native_fields.json')
        hashes[str(file)]=sha(file)
        if name in ['S01R','S02']:
            repair=json.loads((p.parent/'extraction_repair.json').read_text())
            assert repair['exit']==0 and not repair['timeout']
            assert repair['odb_sha256_before']==repair['odb_sha256_after']==sha(p.parent/'e4.odb')
            assert repair['output_sha256']==sha(file)
        else:assert s['extract_exit']==0 and s['fields_available']
        if not conf['builtin']:
            t=p.parent/'trace.csv';a=np.loadtxt(t,delimiter=',',ndmin=2)
            assert a.shape==(s['trace_rows'],55) and np.isfinite(a).all(),'Invalid trace'
            hashes[str(t)]=sha(t)
        records.append({'run':name,'pass':True,**v})
    base=fields('R03');tests=[]
    x=copy.deepcopy(base)
    x=[f for f in x if not (f['step']=='LOAD2' and f['time']==.5)]
    y=copy.deepcopy(base)
    next(f for f in y if f['time']>0)['fields']['S'][1]['data'][0]=float('nan')
    z=copy.deepcopy(base);z.append(copy.deepcopy(next(f for f in z if f['time']>0)))
    for name,obj in [('missing_affected_midpoint',x),('nan_at_second_point',y),('duplicate_frame',z)]:
        try:validate(obj,False,False)
        except AssertionError as e:tests.append({'test':name,'rejected':True,'reason':str(e)})
        else:raise AssertionError('Invalid dataset passed '+name)
    out={'pass':True,'admitted_runs':records,'excluded_attempts':excluded,'negative_parser_tests':tests,'input_hashes':hashes}
    write(ROOT/'results/admission_qa.json',out)
    print('Admission PASS:',len(records),'native runs;',len(tests),'invalid-data tests rejected')
    return out

if __name__=='__main__':run()

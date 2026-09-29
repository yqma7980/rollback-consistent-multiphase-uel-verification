import argparse,csv,json
from pathlib import Path
import numpy as np
from host_runs import ROOT,RUNTIME,sha
from reference.j2_reference import update
CFG=json.loads((ROOT/'config.json').read_text())

def fields(name):
    work=RUNTIME/name
    p=work/('native_fields_v2.json' if name=='S01R' else 'native_fields_v3.json' if name=='S02' else 'native_fields.json')
    return json.loads(p.read_text())

def expected(heldout=False):
    targets=CFG['heldout_strains'] if heldout else [[e,0,0,0,0,0] for e in CFG['axial_levels']]
    prev=np.zeros(6);ep=np.zeros(6);alpha=0.;rows={}
    for k,target in enumerate(targets,1):
        target=np.array(target)
        for tm in ([1.] if k==1 else [.5,1.]):
            eps=prev+tm*(target-prev)
            r=update(eps,ep,alpha)
            rows[('LOAD'+str(k),tm)]=r
            ep=np.array(r['plastic']);alpha=r['alpha']
        prev=target
    return rows

def summarize(name):
    conf=json.loads((RUNTIME/name/'run_config.json').read_text())
    heldout=conf['deck'].startswith('H_');refs=expected(heldout)
    out=[]
    for fr in fields(name):
        if fr['time']==0:continue
        key=(fr['step'],fr['time'])
        if key not in refs:raise ValueError('Unexpected accepted time '+str(key))
        r=refs[key];f=fr['fields'];stress=np.array([v['data'] for v in f['S']])
        if conf['builtin']:alpha=np.array([v['data'] for v in f['PEEQ']])
        elif 'SDV' in f:alpha=np.array([v['data'][6] for v in f['SDV']])
        else:alpha=np.array([v['data'] for v in f['SDV7']])
        se=np.linalg.norm(stress-np.array(r['stress']),axis=1)/max(250,np.linalg.norm(r['stress']))
        ae=np.abs(alpha-r['alpha'])
        u=np.array([v['data'] for v in f['U']]);rf=np.array([v['data'] for v in f['RF']])
        out.append({'step':key[0],'time':key[1],'stress_max_normalized_error':float(max(se)),
                    'alpha_max_error':float(max(ae)),'stress_first_point':stress[0].tolist(),
                    'alpha_first_point':float(alpha[0]),'reference_stress':r['stress'],
                    'reference_alpha':r['alpha'],'net_reaction':rf.sum(axis=0).tolist(),
                    'field_precision':sorted(set(v['precision'] for v in f['S'])),
                    'point_count':len(stress)})
    q={'id':name,'deck':conf['deck'],'frames':out,
       'max_stress_normalized_error':max(x['stress_max_normalized_error'] for x in out),
       'max_alpha_error':max(x['alpha_max_error'] for x in out)}
    q['reference_screen_pass']=q['max_stress_normalized_error']<=2e-5 and q['max_alpha_error']<=2e-7
    trace=RUNTIME/name/'trace.csv'
    if trace.exists():
        a=np.loadtxt(trace,delimiter=',',ndmin=2)
        assert a.shape[1]==55
        # 0:10 metadata, 10:22 strains, 22:29 host, 29:36 used,
        # 36:43 candidate, 43:49 stress, 49:52 FD errors, 52:55 dg/q/f.
        reject=a[:,7]==1;reuse=a[:,7]==2
        smooth=np.abs(a[:,54])>1.0
        good=np.any((a[:,49:51]<=1e-5)&(a[:,50:52]<=1e-5),axis=1)
        q.update(trace_rows=len(a),rejection_call_records=int(sum(reject)),
                 reuse_call_records=int(sum(reuse)),max_used_host_state_difference=float(max(a[:,9])),
                 smooth_calls=int(sum(smooth)),smooth_fd_pass=int(sum(good&smooth)),
                 smooth_fd_fail=int(sum(~good&smooth)),near_switch_calls=int(sum(~smooth)),
                 max_smooth_fd_error=float(np.max(a[smooth,49:52])) if smooth.any() else None)
        q['fault_reused_at_rejected_start']=bool(reuse.any() and reject.any() and set(a[reuse,5]).issubset(set(a[reject,5])))
    return q

def qualification():
    a=summarize('S01R');b=summarize('S02')
    out={'pass':a['reference_screen_pass'] and b['reference_screen_pass'],
         'builtin':a,'umat':b,'source_sha256':sha(ROOT/'src/umat.for'),
         'core_sha256':sha(ROOT/'src/j2core.for')}
    (ROOT/'results/native_qualification.json').write_text(json.dumps(out,indent=2))
    print(json.dumps(out,indent=2));assert out['pass'],'Native reference qualification failed'

def all_results():
    results=[]
    for p in sorted(RUNTIME.glob('*/summary.json')):
        s=json.loads(p.read_text())
        if s['native_complete'] and (p.parent/'native_fields.json').exists():
            results.append(summarize(p.parent.name))
    (ROOT/'results/native_summary.json').write_text(json.dumps(results,indent=2))
    with (ROOT/'results/native_summary.csv').open('w',newline='') as f:
        keys=['id','deck','max_stress_normalized_error','max_alpha_error','reference_screen_pass','rejection_call_records','reuse_call_records','smooth_fd_pass','smooth_fd_fail','near_switch_calls']
        w=csv.DictWriter(f,keys,extrasaction='ignore');w.writeheader();w.writerows(results)
    for r in results:print(r['id'],r['deck'],r['max_stress_normalized_error'],r['max_alpha_error'],r.get('smooth_fd_fail'))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['qualification','all']);args=p.parse_args()
    qualification() if args.mode=='qualification' else all_results()

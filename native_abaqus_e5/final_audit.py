"""Validate all accepted fields, source identities and mechanism witnesses."""
import copy,csv,hashlib,json,shutil,subprocess
from pathlib import Path
import numpy as np
from analyze import ROOT,RUNTIME,analyze,field,update
OLD=ROOT.parent/'M005_E4_MECHANISM_AND_J2_20260929'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def admission(name,frames=None):
    w=RUNTIME/name;s=json.loads((w/'summary.json').read_text())
    if not s['complete'] or s['remaining_processes'] or not s['odb_unchanged']:raise ValueError('Native status')
    f=frames if frames is not None else json.loads((w/'native_fields.json').read_text())
    f=[x for x in f if x['time']>0]
    expected=[]
    for row in s['sta_rows']:
        a=row.split()
        if a[2].endswith('U'):continue
        expected.append((int(a[0]),int(a[1]),float(a[7])))
    got=[(int(x['step'][-1]),x['increment'],x['time']) for x in f]
    if got!=expected:raise ValueError('STA/ODB frame mismatch')
    for x in f:
        for k in ['S','E','U','RF']:
            v,_=field(x,k,k in ['U','RF'])
            if v.shape!=(8,3 if k in ['U','RF'] else 6):raise ValueError('Shape')
        keys=['PE','PEEQ'] if s['deck'].startswith('BUILTIN') else [f'SDV{k}' for k in range(1,8)]
        for k in keys:field(x,k)
    return len(f)
def mechanism():
    a=np.loadtxt(RUNTIME/'R01/trace.csv',delimiter=',');b=np.loadtxt(RUNTIME/'R03/trace.csv',delimiter=',')
    def key(r):return tuple(r[:7])+tuple(r[10:29])
    amap={key(r):r for r in a};matches=[];uses=[]
    for i,r in enumerate(b):
        if r[7]!=2:continue
        prev=[x for x in b[:i] if x[7]==1 and tuple(x[2:4])==tuple(r[2:4]) and x[5]==r[5]]
        if not any(np.array_equal(x[36:43],r[29:36]) for x in prev):raise ValueError('Missing rejection provenance')
        uses.append({'line':i+1,'element':int(r[2]),'ip':int(r[3]),'nonzero_increment':bool(abs(r[16:22]).max()>1e-12),'host_alpha':r[28],'used_alpha':r[35]})
        if key(r) in amap:matches.append((i,r,amap[key(r)]))
    w=ROOT/'rescue_replay';w.mkdir(exist_ok=False)
    shutil.copy2(OLD/'build/evaluate.exe',w/'evaluate.exe')
    q=np.array([np.r_[r[10:16]+r[16:22],r[22:29]] for _,r,_ in matches])
    with (w/'queries.txt').open('w') as f:f.write(str(len(q))+'\n');np.savetxt(f,q,fmt='%.17e')
    p=subprocess.run([str(w/'evaluate.exe')],cwd=w,capture_output=True,timeout=120,creationflags=subprocess.CREATE_NO_WINDOW)
    (w/'process.log').write_bytes(p.stdout+p.stderr)
    if p.returncode:raise RuntimeError('Replay process')
    z=np.loadtxt(w/'answers.txt',ndmin=2)
    if z.shape!=(len(q),52) or not np.isfinite(z).all():raise ValueError('Replay coverage')
    out=[]
    for (i,r,ar),ans in zip(matches,z):
        out.append({'fault_line':i+1,'nonzero_increment':bool(abs(r[16:22]).max()>1e-12),'safe_stress':ar[43:49].tolist(),'fault_stress':r[43:49].tolist(),'restored_error_MPa':float(abs(ans[:6]-ar[43:49]).max())})
    return {'reuse_count':len(uses),'reuse_nonzero':sum(x['nonzero_increment'] for x in uses),'uses':uses,'matched_count':len(matches),'matched_nonzero':sum(x['nonzero_increment'] for x in out),'matched_witnesses':out,'max_rescue_error':max(x['restored_error_MPa'] for x in out),'executable_sha256':sha(w/'evaluate.exe'),'core_sha256':sha(ROOT/'src/j2core.for')}
def main():
    manifest=json.loads((ROOT/'inputs_frozen.json').read_text())
    for rel,h in manifest.items():
        if sha(ROOT/rel)!=h:raise ValueError('Frozen source mismatch '+rel)
    runs=[p.parent.name for p in sorted(RUNTIME.glob('*/summary.json'))]
    if len(runs)!=11:raise ValueError('Expected 11 native attempts')
    counts={n:admission(n) for n in runs};res=[analyze(n) for n in runs]
    f=json.loads((RUNTIME/'R03/native_fields.json').read_text())
    failures=[]
    for mode in ['missing_affected_frame','nonfinite_second_point','duplicate_point']:
        z=copy.deepcopy(f)
        idx=next(i for i,r in enumerate(z) if r['step']=='LOAD2' and r['time']==.5)
        if mode=='missing_affected_frame':z.pop(idx)
        elif mode=='nonfinite_second_point':z[idx]['fields']['S'][1]['data'][0]=float('nan')
        else:z[idx]['fields']['S'][1]['ip']=z[idx]['fields']['S'][0]['ip']
        try:admission('R03',z)
        except ValueError:failures.append(mode)
        else:raise ValueError('Invalid output admitted '+mode)
    repeats=[]
    for a,b in [('R01','T01'),('R03','T02')]:
        repeats.append({'runs':[a,b],'trace_bytes_equal':sha(RUNTIME/a/'trace.csv')==sha(RUNTIME/b/'trace.csv'),'fields_equal':json.loads((RUNTIME/a/'native_fields.json').read_text())==json.loads((RUNTIME/b/'native_fields.json').read_text())})
    rec=[]
    for x in res:
        rows=[r.split() for r in x['sta_rows']]
        rec.append({'run':x['run'],'deck':x['deck'],'accepted_increments':len(x['records']),'equilibrium_iterations_total':sum(int(r[4]) for r in rows),'rejected_attempts':sum(r[2].endswith('U') for r in rows),'max_displacement_error_mm':x['max_u_error_abs_mm'],'max_normalized_stress_error':x['max_stress_error_normalized'],'max_alpha_error':x['max_alpha_error_abs'],'max_balance_error':x['max_balance_error'],'smooth_FD_fail':None if x['trace'] is None else x['trace']['smooth_FD_fail'],'smooth_FD_calls':None if x['trace'] is None else x['trace']['smooth_calls']})
    with (ROOT/'results/summary.csv').open('w',encoding='utf-8-sig',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=rec[0]);wr.writeheader();wr.writerows(rec)
    out={'all_native_complete':True,'frames_per_run':counts,'malformed_output_checks_rejected':failures,'frozen_inputs_unchanged':True,'repeat_checks':repeats,'mechanism':mechanism(),'new_native_attempts':11,'unused_budget':1,'no_further_native_runs_planned':True}
    (ROOT/'results/final_audit.json').write_text(json.dumps(out,indent=2))
    print(json.dumps({k:v for k,v in out.items() if k!='mechanism'},indent=2));print('MECHANISM',out['mechanism']['matched_count'],out['mechanism']['matched_nonzero'],out['mechanism']['max_rescue_error'])
    for a in res:
        if a['run'] in ['R01','R03','R04','R07']:print(a['run'],json.dumps(a['records']))
if __name__=='__main__':main()

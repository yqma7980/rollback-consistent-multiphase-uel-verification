"""Fail-closed field admission and independent load-equilibrium reference."""
import csv,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
RUNTIME=Path('F:/M005_E5_runtime_20260929')
sys.path.insert(0,str(ROOT/'reference'))
from j2_reference import update
def equilibrium(force,ep,alpha):
    lo,hi=-.05,.05
    def ev(x): return update([x,0,0,0,0,0],ep,alpha)
    if not ev(lo)['stress'][0]<force<ev(hi)['stress'][0]:raise ValueError('Unbracketed equilibrium')
    for i in range(100):
        mid=(lo+hi)/2;r=ev(mid);f=r['stress'][0]-force
        if abs(f)<1e-9:return mid,r
        if f>0:hi=mid
        else:lo=mid
    raise RuntimeError('Equilibrium reference did not converge')
def field(fr,key,nodal=False):
    rows=fr['fields'][key]
    ids=[r['node'] if nodal else (r['element'],r['ip']) for r in rows]
    expected=set(range(1,9)) if nodal else {(1,i) for i in range(1,9)}
    if len(rows)!=8 or set(ids)!=expected:raise ValueError('Coverage '+key)
    values=np.array([r['data'] for r in rows],dtype=float)
    if not np.isfinite(values).all():raise ValueError('Nonfinite '+key)
    return values,ids
def analyze(name):
    w=RUNTIME/name;summary=json.loads((w/'summary.json').read_text())
    frames=json.loads((w/'native_fields.json').read_text())
    selected=[f for f in frames if f['time']>0]
    if not selected:raise ValueError('No accepted frames')
    if summary['complete']:
        for s in ['LOAD1','LOAD2','LOAD3']:
            if not any(f['step']==s and abs(f['time']-1)<1e-9 for f in selected):raise ValueError('Missing terminal frame')
    ep=[0.]*6;alpha=0.;prev=(0,0.);records=[]
    for fr in selected:
        step=int(fr['step'][-1]);t=float(fr['time']);order=(step,t)
        if order<=prev:raise ValueError('Frame order/duplicate')
        prev=order;start=[0,100,900][step-1];end=[100,900,50][step-1];load=start+(end-start)*t
        eps,r=equilibrium(load,ep,alpha);ep=r['plastic'];alpha=r['alpha']
        s,_=field(fr,'S');e,_=field(fr,'E');u,nodes=field(fr,'U',True);rf,_=field(fr,'RF',True)
        builtin=summary['deck'].startswith('BUILTIN')
        if builtin:
            a,_=field(fr,'PEEQ');field(fr,'PE')
        else:
            for k in range(1,8):field(fr,'SDV'+str(k))
            a,_=field(fr,'SDV7')
        ref=np.array(r['stress']);stress_error=float(np.max(np.linalg.norm(s-ref,axis=1))/max(250,np.linalg.norm(ref)))
        ux=u[[i for i,n in enumerate(nodes) if n in [2,4,6,8]],0]
        reaction=float(sum(rf[i,0] for i,n in enumerate(nodes) if n in [1,3,5,7]))
        records.append({'run':name,'deck':summary['deck'],'step':step,'time':t,'load_N':load,'reference_e11':eps,'native_u1_mean_mm':float(ux.mean()),'native_u1_range_mm':float(np.ptp(ux)),'strain_error_abs':float(np.max(np.abs(e[:,0]-eps))),'u_error_abs_mm':float(np.max(np.abs(ux-eps))),'stress_error_normalized':stress_error,'alpha_error_abs':float(np.max(np.abs(a-alpha))),'native_alpha_mean':float(a.mean()),'reference_alpha':alpha,'reaction_N':reaction,'balance_error_normalized':abs(reaction+load)/max(1,abs(load))})
    tr=None
    if (w/'trace.csv').exists():
        z=np.loadtxt(w/'trace.csv',delimiter=',',ndmin=2)
        if z.shape[1]!=55 or not np.isfinite(z).all():raise ValueError('Invalid trace')
        smooth=abs(z[:,54])>1
        good=(z[:,49:51]<=1e-5).all(axis=1)|(z[:,50:52]<=1e-5).all(axis=1)
        tr={'calls':len(z),'smooth_calls':int(sum(smooth)),'smooth_FD_fail':int(sum(smooth&~good)),'near_switch':int(sum(~smooth)),'rejected_write_calls':int(sum(z[:,7]==1)),'private_reuse_calls':int(sum(z[:,7]==2)),'nonzero_reuse':int(sum((z[:,7]==2)&(abs(z[:,16:22]).max(axis=1)>1e-12)))}
    out={'run':name,'deck':summary['deck'],'complete':summary['complete'],'accepted_frames':len(records),'max_stress_error_normalized':max(r['stress_error_normalized'] for r in records),'max_strain_error_abs':max(r['strain_error_abs'] for r in records),'max_alpha_error_abs':max(r['alpha_error_abs'] for r in records),'max_u_error_abs_mm':max(r['u_error_abs_mm'] for r in records),'max_balance_error':max(r['balance_error_normalized'] for r in records),'trace':tr,'records':records,'sta_rows':summary['sta_rows']}
    return out
def main():
    runs=[p.parent.name for p in sorted(RUNTIME.glob('*/summary.json'))]
    results=[analyze(n) for n in runs]
    (ROOT/'results/all_results.json').write_text(json.dumps(results,indent=2))
    rec=[r for a in results for r in a['records']]
    with (ROOT/'results/accepted_history.csv').open('w',encoding='utf-8-sig',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=rec[0]);wr.writeheader();wr.writerows(rec)
    if all(x in runs for x in ['Q01','Q02']):
        q=[a for a in results if a['run'] in ['Q01','Q02']]
        ok=all(a['complete'] and a['max_stress_error_normalized']<=2e-5 and a['max_strain_error_abs']<=2e-7 and a['max_alpha_error_abs']<=2e-7 for a in q)
        (ROOT/'results/qualification_force.json').write_text(json.dumps({'pass':ok,'runs':[a['run'] for a in q]},indent=2))
    print(json.dumps([{k:v for k,v in a.items() if k not in ['records','sta_rows']} for a in results],indent=2))
if __name__=='__main__':main()

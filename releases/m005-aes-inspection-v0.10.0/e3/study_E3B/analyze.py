"""Read-only trace analysis; no solver invocation or altered source records."""
from pathlib import Path
from collections import defaultdict
import csv, json, hashlib, math

ROOT=Path(__file__).resolve().parent
RT=Path('F:/M005_E3B_runtime_20260928')
OLD=Path('F:/M005_E2_runtime_20260928/G1B')
OUT=ROOT/'results';OUT.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(run):
    calls={}
    with (RT/run/'e3_trace.csv').open(newline='') as f:
        for r in csv.reader(f):
            tag=r[0];n=int(r[1])
            if tag=='ENTRY':
                calls[n]={'meta':tuple(float(x) for x in r[2:]),'U':[], 'DU':[],
                          'SVIN':[],'RHS':[],'J':[],'SVOUT':[],'cache':defaultdict(dict)}
            elif tag=='U':
                calls[n]['U'].append(float(r[3]));calls[n]['DU'].append(float(r[4]))
            elif tag in ['SVIN','RHS','J','SVOUT']:
                calls[n][tag].append(float(r[-1]))
            elif tag=='CACHE':
                calls[n]['cache'][int(r[3])][int(r[2])]=list(map(float,r[4:]))
            elif tag=='EXIT':calls[n]['pnewdt']=float(r[2])
            else:raise ValueError(tag)
    for n,c in calls.items():
        for k,l in [('U',16),('DU',16),('SVIN',192),('RHS',16),('J',256),('SVOUT',192)]:
            assert len(c[k])==l,(run,n,k,len(c[k]))
            assert all(math.isfinite(x) for x in c[k]),(run,n,k)
        assert len(c['cache'])==4 and 'pnewdt' in c
        assert all(set(v)=={0,1,2} for v in c['cache'].values())
    return calls
def maxdiff(a,b):
    assert len(a)==len(b)
    return max((abs(x-y) for x,y in zip(a,b)),default=0)
def numeric_leaves(o):
    if isinstance(o,dict):
        for k in sorted(o):
            if k in ['odb','path']:continue
            yield from numeric_leaves(o[k])
    elif isinstance(o,list):
        for v in o:yield from numeric_leaves(v)
    elif isinstance(o,(int,float)):yield o

allcalls={r:read(r) for r in ['R01','R02']}
summary={'source_sha256':sha(ROOT/'run_context/inputs/C0_private.for'), 'runs':{},'comparisons':[]}
mutation_rows=[]
for r,cs in allcalls.items():
    run=json.loads((RT/r/'run_summary.json').read_text())
    assert run['native_complete']
    init=fallback=step3_mut=step3_write_branches=0;refs=[];incoming_refs=[]
    for n,c in cs.items():
        step,inc,elem,lf,t1,t2,dt=c['meta']
        for gp,ph in c['cache'].items():
            b,mid,end=[ph[x] for x in [0,1,2]]
            iw=b[0]!=1
            fw=mid[1]!=end[1] or mid[2:4]!=end[2:4]
            init+=iw;fallback+=fw
            mut=iw or mid[1]!=b[1] or end[1]!=mid[1]
            if step==3:
                step3_mut+=mut;refs.append(end[1]);incoming_refs.append(b[2])
                fallback_predicate=(abs(mid[3])<.5 or abs(mid[4])<1e-20 or abs(mid[5])<1e-20 or math.sqrt(sum(x*x for x in mid[6:9]))<1e-20)
                step3_write_branches+=bool(iw or fallback_predicate)
            mutation_rows.append({'run':r,'call':n,'step':step,'inc':inc,'element':elem,'gp':gp,
                 'time':t2,'dtime':dt,'initialization':iw,'fallback_change':fw,
                 'cache_before':b[1] if b[0]==1 else 'UNINITIALIZED',
                 'after_init':mid[1],'after_fallback':end[1],
                 'old_reference_argument':b[2],'old_valid_flag':b[3],
                 'old_stress_norm':math.sqrt(sum(x*x for x in b[6:9]))})
    oldr={'R01':'R01','R02':'R03','R03':'R05','R04':'R07'}[r]
    a=json.loads((RT/r/'native_fields.json').read_text())
    b=json.loads((OLD/oldr/'native_fields.json').read_text())
    nd=maxdiff(list(numeric_leaves(a)),list(numeric_leaves(b)))
    summary['runs'][r]={'calls':len(cs),'gauss_point_calls':4*len(cs),'initializations':init,
       'fallback_changes':fallback,'step3_cache_mutations':step3_mut,'step3_write_branch_predicates_true':step3_write_branches,'step3_cache_range':[min(refs),max(refs)],
       'step3_old_reference_argument_range':[min(incoming_refs),max(incoming_refs)],
       'native_observer_max_difference':nd,'sta_same_as_E2':run['sta_rows']==json.loads((OLD/oldr/'run_summary.json').read_text())['sta_rows'],
       'trace_sha256':sha(RT/r/'e3_trace.csv'),'native_complete':True,
       'rejected_step3_calls':sum(c['meta'][0]==3 and c['meta'][-1]==60 and c['pnewdt']<1 for c in cs.values())}
    assert nd==0, 'Observer noninterference failed for native saved fields'

for p,q in [('R01','R02')]:
    a=allcalls[p];b=allcalls[q]
    # Read back incoming increment state, independent of trial iterates.
    def begins(cs):
        out={}
        for c in cs.values():
            s,i,e,l,t1,t2,dt=c['meta']
            key=(s,i,e,t1,t2)
            if s==3:out.setdefault(key,c['SVIN'])
        return out
    ai=begins(a);bi=begins(b);shared=sorted(set(ai)&set(bi))
    entry=max((maxdiff(ai[k],bi[k]) for k in shared),default=None)
    matched=defaultdict(list)
    for c in a.values():
        k=(c['meta'],tuple(c['U']),tuple(c['DU']),tuple(c['SVIN']))
        matched[k].append(c)
    pairs=[]
    for c in b.values():
        k=(c['meta'],tuple(c['U']),tuple(c['DU']),tuple(c['SVIN']))
        if c['meta'][0]==3 and k in matched:pairs.append((matched[k][0],c))
    summary['comparisons'].append({'paths':[p,q], 'shared_increment_entry_groups':len(shared),
        'entry_keys':shared,'entry_state_maxdiff':entry,'entry_scalar_comparisons':len(shared)*192,
        'matched_step3_calls':len(pairs),
        'matched_outputs_maxdiff':{k:max((maxdiff(x[k],y[k]) for x,y in pairs),default=None) for k in ['RHS','J','SVOUT']}})
summary['fresh_trace_repeat']='NOT_EXECUTED; only one instrumented process per path in E3B'
with (OUT/'cache_events.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(mutation_rows[0]));w.writeheader();w.writerows(mutation_rows)
(OUT/'summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))

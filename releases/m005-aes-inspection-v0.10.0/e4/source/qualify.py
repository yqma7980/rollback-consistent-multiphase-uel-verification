import json
import numpy as np
from standalone import ROOT,evaluate,sha
from reference.j2_reference import update

cfg=json.loads((ROOT/'config.json').read_text())
paths={
 'elastic_hydro':[[.0002,0,0,0,0,0],[.002,.002,.002,0,0,0]],
 'axial':[[x,0,0,0,0,0] for x in [.0005,.00325,.006,.0035,.001,-.003]],
 'shear':[[0,0,0,x,0,0] for x in [.0001,.004,.008,.002,-.006]],
 'heldout':cfg['heldout_strains']}
queries=[];labels=[];refs=[]
for name,path in paths.items():
    ep=np.zeros(6);alpha=0.
    for i,eps in enumerate(path):
        queries.append(list(eps)+list(ep)+[alpha]);labels.append(name+'_'+str(i))
        r=update(eps,ep,alpha);refs.append(r)
        ep=np.array(r['plastic']);alpha=r['alpha']
base=evaluate(queries,'qualification_base')
repeat=evaluate(queries,'qualification_repeat')
fd_queries=[]
for q in queries:
    for h in cfg['fd_steps']:
        for j in range(6):
            for sign in [1,-1]:
                x=list(q);x[j]+=sign*h;fd_queries.append(x)
fd=evaluate(fd_queries,'qualification_derivatives')
rows=[]
for i,(q,a,r,name) in enumerate(zip(queries,base,refs,labels)):
    stress=np.array(r['stress']);ep=np.array(r['plastic'])
    se=float(np.linalg.norm(a[:6]-stress)/max(250,np.linalg.norm(stress)))
    ee=float(np.max(np.abs(a[6:12]-ep)));ae=abs(a[12]-r['alpha'])
    errors=[]
    for k,h in enumerate(cfg['fd_steps']):
        block=fd[i*36+k*12:i*36+(k+1)*12,:6]
        jac=((block[::2]-block[1::2])/(2*h)).T
        errors.append(float(np.linalg.norm(jac-a[13:49].reshape(6,6))/max(1,np.linalg.norm(jac))))
    adjacent=any(errors[j]<1e-5 and errors[j+1]<1e-5 for j in [0,1])
    tr=abs(sum(a[6:9]));inc=a[12]-q[12]
    ok=se<=1e-8 and ee<=1e-10 and ae<=1e-10 and adjacent and tr<=1e-12 and inc>=-1e-14
    rows.append({'case':name,'stress_relative_error':se,'plastic_max_error':ee,
                 'alpha_error':ae,'fd_errors':errors,'plastic_trace':tr,'alpha_increment':inc,'pass':bool(ok)})
out={'pass':all(r['pass'] for r in rows) and np.array_equal(base,repeat),
     'core_sha256':sha(ROOT/'src/j2core.for'),'config_sha256':sha(ROOT/'config.json'),
     'reference_sha256':sha(ROOT/'reference/j2_reference.py'),
     'fresh_process_answers_identical':sha(ROOT/'standalone_runs/qualification_base/answers.txt')==sha(ROOT/'standalone_runs/qualification_repeat/answers.txt'),
     'cases':rows,'cases_are_independent_defects':False}
(ROOT/'results').mkdir(exist_ok=True)
(ROOT/'results/qualification.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
assert out['pass'],'Qualification failed; no fault/native UMAT study admission'

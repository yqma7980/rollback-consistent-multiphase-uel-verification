"""Derived constitutive potentials, not an independent native energy balance."""
import csv,json
import numpy as np
from host_runs import ROOT
from native_analysis import fields,expected

cfg=json.loads((ROOT/'config.json').read_text())
rows=[]
for name,heldout in [('R01',False),('R03',False),('H03',True),('H04',True)]:
    targets=cfg['heldout_strains'] if heldout else [[e,0,0,0,0,0] for e in cfg['axial_levels']]
    refs=expected(heldout)
    for f in fields(name):
        if f['time']==0:continue
        k=int(f['step'][4:])-1;t=f['time'];target=np.array(targets[k]);prev=np.array(targets[k-1]) if k else np.zeros(6)
        eps=prev+t*(target-prev)
        vals=f['fields'];sig=np.array(vals['S'][0]['data'])
        ep=np.array([vals['SDV'+str(i)][0]['data'] for i in range(1,7)])
        a=vals['SDV7'][0]['data'];r=refs[(f['step'],t)]
        rr={'run':name,'step':f['step'],'time':t,'point':'element1/ip1',
          'elastic_potential_MPa':.5*float(sig@(eps-ep)),
          'hardening_potential_MPa':1000*a*a,'plastic_dissipation_model_MPa':250*a,
          'reference_elastic_potential_MPa':.5*float(np.array(r['stress'])@(eps-np.array(r['plastic']))),
          'reference_hardening_potential_MPa':1000*r['alpha']**2,
          'reference_plastic_dissipation_model_MPa':250*r['alpha']}
        rows.append(rr)
with (ROOT/'results/derived_constitutive_potentials.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,rows[0].keys());w.writeheader();w.writerows(rows)
print('Derived potentials written. No full work/energy-balance certification.')

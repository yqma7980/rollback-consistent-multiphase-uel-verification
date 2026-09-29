import json
import numpy as np
from causal_analysis import load,key
from host_runs import ROOT,write

out=[]
for safe,fault in [('R01','R03'),('H03','H04')]:
    a=load(safe);b=load(fault)
    keys={key(r) for r in a if r[0]==2 and r[6]<=.5}
    reuse=[r for r in b if r[7]==2]
    matched=[r for r in reuse if key(r) in keys]
    out.append({'runs':[safe,fault],'all_reuse_calls':len(reuse),
      'matched_reuse_calls':len(matched),
      'matched_zero_strain_increment_calls':int(sum(np.max(np.abs(r[16:22]))<=1e-12 for r in matched)),
      'matched_nonzero_strain_increment_calls':int(sum(np.max(np.abs(r[16:22]))>1e-12 for r in matched)),
      'unmatched_reuse_calls':len(reuse)-len(matched),
      'zero_increment_interpretation':'Native initialization/predictor callback, not independently an accepted material state. Accepted consequences are taken from the ODB, not this callback.'})
write(ROOT/'results/causal_call_modes.json',out)
print(json.dumps(out,indent=2))

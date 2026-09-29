"""Post-processing only: use matched recorded inputs, never arm names as method inputs."""
import json,csv
import numpy as np
from host_runs import ROOT,RUNTIME,sha
from native_analysis import fields,summarize
from standalone import evaluate

def load(name):return np.loadtxt(RUNTIME/name/'trace.csv',delimiter=',',ndmin=2)
def key(row):return tuple(row[:7])+tuple(row[10:29])
def chain(safe,fault,label):
    a=load(safe);b=load(fault)
    amap={key(r):r for r in a if r[0]==2 and r[6]<=.5}
    witnesses=[];queries=[]
    for idx,r in enumerate(b):
        if r[7]!=2 or key(r) not in amap:continue
        ar=amap[key(r)]
        rejects=[x for x in b if x[7]==1 and tuple(x[2:4])==tuple(r[2:4]) and x[5]==r[5]]
        retained=any(np.array_equal(x[36:43],r[29:36]) for x in rejects)
        eps=r[10:16]+r[16:22]
        queries.append(list(eps)+list(r[22:29]))
        witnesses.append({'fault_trace_line':idx+1,'element':int(r[2]),'ip':int(r[3]),
          'start_time':float(r[5]),'dtime':float(r[6]),'host_input_match':True,
          'used_state_equals_rejected_candidate':retained,
          'host_old_alpha':float(r[28]),'used_alpha':float(r[35]),
          'safe_stress':ar[43:49].tolist(),'fault_stress':r[43:49].tolist(),
          'stress_difference_MPa':(r[43:49]-ar[43:49]).tolist(),
          'fault_fd_errors':r[49:52].tolist()})
    assert witnesses and all(w['used_state_equals_rejected_candidate'] for w in witnesses)
    rescue=evaluate(queries,'matched_state_rescue_'+label)
    for w,z in zip(witnesses,rescue):
        w['restored_state_stress_max_error_MPa']=float(np.max(np.abs(z[:6]-w['safe_stress'])))
    return {'safe':safe,'fault':fault,'matched_reuse_calls':len(witnesses),'witnesses':witnesses,
            'max_rescue_error_MPa':max(w['restored_state_stress_max_error_MPa'] for w in witnesses)}

def repetition(a,b):
    x=load(a);y=load(b)
    return {'runs':[a,b],'trace_shape_equal':x.shape==y.shape,
       'trace_decimal_arrays_identical':bool(np.array_equal(x,y)),
       'native_extracted_fields_identical':fields(a)==fields(b),
       'trace_sha256':[sha(RUNTIME/n/'trace.csv') for n in [a,b]]}

def matched(a,b):
    af={(f['step'],f['time']):f for f in fields(a) if f['time']>0}
    out=[]
    for bf in fields(b):
        k=(bf['step'],bf['time'])
        if bf['time']==0 or k not in af:continue
        aa=af[k]
        row={'step':k[0],'time':k[1]}
        for fld in ['S','U','RF']:
            x=np.array([v['data'] for v in aa['fields'][fld]])
            y=np.array([v['data'] for v in bf['fields'][fld]])
            row[fld+'_max_absolute_difference']=float(np.max(np.abs(x-y)))
        out.append(row)
    return {'runs':[a,b],'frames':out}

def diagnoses(name):
    s=summarize(name);t=load(name)
    # Fully informed traditional checks: no intervention flag or arm label input.
    state_alarm=bool(np.max(t[:,9])>1e-10)
    derivative_alarm=bool(s['smooth_fd_fail']>0)
    reference_alarm=not s['reference_screen_pass']
    return {'run':name,'observed_state_ownership_discrepancy':state_alarm,
       'observed_derivative_discrepancy':derivative_alarm,'reference_history_discrepancy':reference_alarm,
       'fully_informed_conventional_check_has_all_these_inputs':True,
       'incremental_detection_advantage_established':False}

if __name__=='__main__':
    out={'primary_chain':chain('R01','R03','axial'),
         'second_path_chain':chain('H03','H04','mixed'),
         'repeats':[repetition('R01','T01'),repetition('R03','T02')],
         'field_contrasts':[matched('S02','R01'),matched('R02','R03'),matched('R01','R03'),matched('H02','H03'),matched('H03','H04')],
         'four_way_diagnostic_records':[diagnoses(n) for n in ['R01','R03','R05','R07']],
         'limitations':['Injected fault, not historical CAP_REF causality',
           'Prescribed deformation, not Newton convergence evidence',
           'Independent implementations share the same established material model',
           'No superiority over equally informed conventional checks']}
    (ROOT/'results/causal_analysis.json').write_text(json.dumps(out,indent=2))
    print(json.dumps({'primary_matched':out['primary_chain']['matched_reuse_calls'],
                     'secondary_matched':out['second_path_chain']['matched_reuse_calls'],
                     'primary_rescue_error':out['primary_chain']['max_rescue_error_MPa'],
                     'secondary_rescue_error':out['second_path_chain']['max_rescue_error_MPa'],
                     'repeats':out['repeats']},indent=2))

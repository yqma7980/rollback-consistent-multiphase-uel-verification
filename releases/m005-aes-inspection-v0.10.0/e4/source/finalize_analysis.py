import subprocess,sys
from host_runs import ROOT,sha
from admission_qa import run
from native_analysis import all_results

qa=run()
all_results()
for script in ['causal_analysis.py','energy_audit.py','call_mode_qa.py']:
    p=subprocess.run([sys.executable,script],cwd=ROOT,capture_output=True,text=True,timeout=120)
    print(p.stdout)
    if p.returncode:print(p.stderr)
    assert p.returncode==0,script+' failed'
assert all(sha(p)==h for p,h in qa['input_hashes'].items()),'Record changed during analysis'
print('FINAL_ANALYSIS_ADMITTED_WITH_COMPLETENESS_AND_FINITE_VALUE_GATES')

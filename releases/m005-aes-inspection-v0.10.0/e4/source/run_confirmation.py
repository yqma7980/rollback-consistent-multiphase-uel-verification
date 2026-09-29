import json
from host_runs import ROOT,RUNTIME,run,sha,write
from native_analysis import summarize

# Consume only the remaining slots in the original 16-launch budget.
assert (RUNTIME/'R07/science_summary.json').exists(),'Primary matrix incomplete'
manifest=json.loads((ROOT/'MATRIX_FROZEN_MANIFEST.json').read_text())
rows=[('H01','H_BUILTIN'),('H02','H_A_P0'),('H03','H_A_P1'),('H04','H_B_P1'),
      ('T01','A_P1'),('T02','B_P1')]
for name,deck in rows:
    assert all(sha(p)==h for p,h in manifest.items()),'Frozen file changed'
    run(name,deck)
    s=summarize(name);write(RUNTIME/name/'science_summary.json',s)
    if 'B_' not in deck:
        assert s['reference_screen_pass'],'Second-path reference/control failed; STOP'
    if deck.endswith('P1'):
        assert s['rejection_call_records']>0,'Rejection absent; STOP'
        if 'B_' in deck:assert s['reuse_call_records']>0,'Private-state reuse absent; STOP'
    print('CONFIRMED',name,deck,s['max_stress_normalized_error'],flush=True)
print('BOUNDED_E4_NATIVE_BATCH_COMPLETE',flush=True)

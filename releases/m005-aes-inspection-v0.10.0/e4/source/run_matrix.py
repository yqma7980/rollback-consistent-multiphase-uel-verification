import json
from host_runs import ROOT,RUNTIME,run,sha,write
from native_analysis import summarize

q=json.loads((ROOT/'results/native_qualification.json').read_text())
assert q['pass']
assert q['source_sha256']==sha(ROOT/'src/umat.for')
assert q['core_sha256']==sha(ROOT/'src/j2core.for')
frozen=list((ROOT/'src').glob('*'))+list((ROOT/'decks_v2').glob('*'))
frozen += [ROOT/n for n in ['PROTOCOL.md','config.json','extract_odb.py','host_runs.py','native_analysis.py','run_matrix.py']]
manifest={str(p):sha(p) for p in frozen if p.is_file()}
assert not (ROOT/'MATRIX_FROZEN_MANIFEST.json').exists()
write(ROOT/'MATRIX_FROZEN_MANIFEST.json',manifest)
rows=[('R01','A_P1'),('R02','B_P0'),('R03','B_P1'),('R04','C_P0'),
      ('R05','C_P1'),('R06','D_P0'),('R07','D_P1')]
for name,deck in rows:
    assert all(sha(p)==h for p,h in manifest.items()),'Frozen file changed'
    run(name,deck)
    s=summarize(name)
    write(RUNTIME/name/'science_summary.json',s)
    if deck.endswith('P1'):
        assert s['rejection_call_records']>0,'Intended rejection not observed; STOP'
        if deck[0] in 'BD':assert s['reuse_call_records']>0,'Injected state reuse not observed; STOP'
    if deck[0] in 'AC' or deck.endswith('P0'):
        assert s['reference_screen_pass'],'Control deviates from reference; STOP'
    print('ADMITTED',name,deck,s['max_stress_normalized_error'],s.get('smooth_fd_fail'),flush=True)
print('FOUR_ARM_MATRIX_COMPLETE; S02 supplies A_P0 once, not an extra replicate',flush=True)

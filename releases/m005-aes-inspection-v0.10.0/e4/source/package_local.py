"""Local delivery only. No network, publication, repository mutation or solver run."""
import csv,hashlib,json,zipfile
from pathlib import Path
from host_runs import ROOT,RUNTIME,sha,write,processes

assert not processes(),'Do not freeze while a solver is active'
assert (ROOT/'results/causal_analysis.json').is_file()
delivery=ROOT/'delivery';delivery.mkdir(exist_ok=False)
historical=[]
with (ROOT/'HISTORICAL_INPUT_MANIFEST.csv').open(encoding='utf-8-sig',newline='') as f:
    for r in csv.DictReader(f):
        ok=sha(r['path']).lower()==r['sha256'].lower()
        historical.append({'path':r['path'],'unchanged':ok})
assert all(r['unchanged'] for r in historical)
frozen=json.loads((ROOT/'MATRIX_FROZEN_MANIFEST.json').read_text())
assert all(sha(p)==h for p,h in frozen.items()),'Frozen scientific source changed'
source_files=[p for p in ROOT.rglob('*') if p.is_file() and not any(x in p.parts for x in ['delivery','archive_delivery_cp936','build','standalone_runs','__pycache__']) and p.suffix.lower() not in ['.exe','.dll','.obj','.mod','.pyc']]
with zipfile.ZipFile(delivery/'M005_E4_SOURCE_AND_REPORTS.zip','x',zipfile.ZIP_DEFLATED) as z:
    for p in source_files:z.write(p,p.relative_to(ROOT))

allowed={'.md','.json','.csv','.txt','.inp','.for','.f90','.py','.cmd','.log','.sta','.msg','.dat'}
inspection=[]
for base,label in [(RUNTIME,'native'),(ROOT/'standalone_runs','standalone')]:
    for p in base.rglob('*'):
        if not p.is_file() or any(x in p.parts for x in ['scratch','temp','__pycache__']):continue
        if p.suffix.lower() in allowed:inspection.append((p,label+'/'+p.relative_to(base).as_posix()))
manifest=[{'path':name,'bytes':p.stat().st_size,'sha256':sha(p)} for p,name in inspection]
with (delivery/'M005_E4_INSPECTION_MANIFEST.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,['path','bytes','sha256']);w.writeheader();w.writerows(manifest)
with zipfile.ZipFile(delivery/'M005_E4_INSPECTION_RECORDS.zip','x',zipfile.ZIP_DEFLATED) as z:
    for p,name in inspection:z.write(p,name)
    z.write(delivery/'M005_E4_INSPECTION_MANIFEST.csv','manifest_sha256.csv')
    z.writestr('README.txt','Local E4 inspection records, including failed attempts and negative outcomes. Manifest excludes itself and this README. Native ODB and compiled/commercial objects are excluded from this portable inspection ZIP but retained locally. This is not a complete cross-machine solver reproduction package. No public release or DOI was created.\n')
for p in ROOT.glob('M005_E4_*.md'):
    (delivery/p.name).write_bytes(p.read_bytes())
for name in ['FINAL_INDEPENDENT_QA.md','LEGACY_CAP_REF_REACHABILITY_AUDIT.md']:
    (delivery/name).write_bytes((ROOT/name).read_bytes())
for name in ['native_summary.csv','causal_analysis.json','qualification.json','native_qualification.json','derived_constitutive_potentials.csv']:
    (delivery/name).write_bytes((ROOT/'results'/name).read_bytes())
qa={'historical_files_unchanged':historical,'matrix_frozen_inputs_unchanged':True,
    'source_zip_members':len(source_files),'inspection_record_count':len(inspection),
    'zip_integrity':{},'all_native_attempts':[], 'no_active_solver':not processes(),
    'no_manuscript_edit':True,'no_upload':True}
for p in RUNTIME.glob('*/summary.json'):qa['all_native_attempts'].append(json.loads(p.read_text()))
for zp in delivery.glob('*.zip'):
    with zipfile.ZipFile(zp) as z:
        assert z.testzip() is None
        qa['zip_integrity'][zp.name]='PASS'
        if 'INSPECTION_RECORDS' in zp.name:
            for r in manifest:assert hashlib.sha256(z.read(r['path'])).hexdigest()==r['sha256']
write(delivery/'M005_E4_PACKAGE_QA.json',qa)
with (delivery/'M005_E4_FINAL_MANIFEST.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,['filename','bytes','sha256']);w.writeheader()
    for p in sorted(delivery.iterdir()):
        if p.name!='M005_E4_FINAL_MANIFEST.csv':w.writerow({'filename':p.name,'bytes':p.stat().st_size,'sha256':sha(p)})
print(json.dumps({'delivery':str(delivery),'files':len(list(delivery.iterdir())),
                 'native_attempts':len(qa['all_native_attempts']),
                 'native_successes':sum(r['native_complete'] for r in qa['all_native_attempts']),
                 'source_members':len(source_files),'inspection_records':len(inspection)},indent=2))

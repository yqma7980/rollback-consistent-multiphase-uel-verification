"""Hash completed native outputs; does not execute any solver."""
import csv,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
RUNTIME=Path('F:/M005_E5_runtime_20260929')
rows=[]
for p in sorted(RUNTIME.rglob('*')):
    if p.is_file() and not any(x in p.parts for x in ['scratch','temp']):
        rows.append({'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'portable_inspection':'NO' if p.suffix.lower() in ['.odb','.dll','.lib','.exp','.obj','.exe','.sim','.stt','.prt','.mdl','.ipm','.pac','.res'] else 'SELECTED_TEXT_RECORDS'})
with (ROOT/'results/native_output_manifest.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
print(len(rows),'native files hashed, including preserved local ODBs')

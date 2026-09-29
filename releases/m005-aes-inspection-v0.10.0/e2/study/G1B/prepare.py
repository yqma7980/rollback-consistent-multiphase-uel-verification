import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from run_g0 import sha

previous = ROOT.parent / 'G1'
frozen = json.loads((previous / 'FROZEN_MANIFEST.json').read_text())
for item in frozen['files']:
    assert sha(Path(item['path'])) == item['sha256'], item['path']
(ROOT / 'inputs').mkdir(exist_ok=False)
for p in (previous / 'inputs').iterdir():
    if p.is_file():
        shutil.copy2(p, ROOT / 'inputs' / p.name)
shutil.copy2(previous / 'extract_odb.py', ROOT / 'extract_odb.py')
paths = list((ROOT / 'inputs').iterdir()) + [ROOT/'PROTOCOL.md', ROOT/'run.py',
    ROOT/'extract_odb.py', previous/'run_g1.py', ROOT.parent/'run_g0.py',
    ROOT.parent/'launch_g0.cmd']
manifest = {'budget': {'short': 2, 'formal': 8, 'seconds_per_run': 600, 'cpus': 1},
    'authorization': 'User explicitly approved bounded correction batch',
    'files': [{'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p)} for p in paths]}
(ROOT/'FROZEN_MANIFEST.json').write_text(json.dumps(manifest, indent=2))
print(json.dumps(manifest, indent=2))

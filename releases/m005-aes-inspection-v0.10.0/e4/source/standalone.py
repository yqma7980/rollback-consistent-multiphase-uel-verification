"""Read-only physics evaluation of frozen queries in isolated process folders."""
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / 'build'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def build():
    BUILD.mkdir(exist_ok=False)
    for name in ['j2core.for','evaluate.f90','build.cmd']:
        shutil.copy2(ROOT/'src'/name, BUILD/name)
    p = subprocess.run(['cmd.exe','/d','/c','build.cmd'], cwd=BUILD,
                       capture_output=True, timeout=120,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    (BUILD/'launcher.log').write_bytes(p.stdout+p.stderr)
    assert p.returncode == 0 and (BUILD/'evaluate.exe').is_file(), 'Build failed'


def evaluate(queries, name):
    work=ROOT/'standalone_runs'/name
    work.mkdir(parents=True,exist_ok=False)
    q=np.asarray(queries,dtype=float).reshape((-1,13))
    with (work/'queries.txt').open('w') as f:
        f.write(str(len(q))+'\n')
        np.savetxt(f,q,fmt='%.17e')
    shutil.copy2(BUILD/'evaluate.exe',work/'evaluate.exe')
    p=subprocess.run([str(work/'evaluate.exe')],cwd=work,capture_output=True,
                     timeout=120,creationflags=subprocess.CREATE_NO_WINDOW)
    (work/'process.log').write_bytes(p.stdout+p.stderr)
    assert p.returncode==0, 'Evaluation failed'
    a=np.loadtxt(work/'answers.txt',ndmin=2)
    assert a.shape==(len(q),52) and np.isfinite(a).all(), a.shape
    (work/'manifest.json').write_text(json.dumps({
        'queries_sha256':sha(work/'queries.txt'), 'answers_sha256':sha(work/'answers.txt'),
        'executable_sha256':sha(work/'evaluate.exe'), 'source_sha256':sha(ROOT/'src/j2core.for'),
        'rows':len(q),'exit_code':p.returncode},indent=2))
    return a


if __name__=='__main__':
    build()
    print('BUILT',sha(BUILD/'evaluate.exe'))

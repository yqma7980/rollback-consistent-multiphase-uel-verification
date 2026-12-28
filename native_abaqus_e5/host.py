"""Bounded native runner. Uses E4 process wrapper but independent E5 paths."""
import csv,hashlib,json,os,re,shutil,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/'M005_E4_MECHANISM_AND_J2_20260929'
sys.path.insert(0,str(OLD))
from host_runs import invoke,processes
RUNTIME=Path('F:/M005_E5_runtime_20260929')
ABAQUS=r'C:\Program Files\SIMULIA\Commands\abaqus.bat'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2),encoding='utf-8')
def run(name,deck):
    if processes():raise RuntimeError('Existing native process')
    manifest=json.loads((ROOT/'inputs_frozen.json').read_text())
    for p,h in manifest.items():
        if sha(ROOT/p)!=h:raise RuntimeError('Frozen input changed: '+p)
    attempts=list(RUNTIME.glob('*/run_config.json'))
    if len(attempts)>=12:raise RuntimeError('Native attempt budget exhausted')
    builtin=deck.startswith('BUILTIN')
    if name not in ['Q01','Q02']:
        q=json.loads((ROOT/'results/qualification_force.json').read_text())
        if not q['pass']:raise RuntimeError('Qualification did not pass')
    w=RUNTIME/name;w.mkdir(parents=True,exist_ok=False)
    for folder in ['temp','scratch']:(w/folder).mkdir()
    shutil.copy2(ROOT/'decks'/f'{deck}.inp',w/'model.inp')
    shutil.copy2(ROOT/'extract_odb.py',w/'extract_odb.py')
    if not builtin:(w/'umat_all.for').write_bytes((ROOT/'src/umat.for').read_bytes()+b'\n'+(ROOT/'src/j2core.for').read_bytes())
    launch=r'''@echo off
setlocal
call "C:\Program Files (x86)\Microsoft Visual Studio\2017\Professional\VC\Auxiliary\Build\vcvars64.bat" > vcvars.log 2>&1
if errorlevel 1 exit /b 10
call "C:\Program Files (x86)\Intel\oneAPI\setvars.bat" intel64 > oneapi.log 2>&1
if errorlevel 1 exit /b 11
set "L=C:\Program Files (x86)\Microsoft Visual Studio\2017\Professional\VC\Tools\MSVC\14.16.27023\lib\x64"
set "LIB=%L%;%LIB%"
set "LIBPATH=%L%;%LIBPATH%"
call "'''+ABAQUS+'" job=e5 input=model.inp '+('' if builtin else 'user=umat_all.for ')+'''cpus=1 mp_mode=threads scratch="%CD%\scratch" interactive > abaqus_console.log 2>&1
exit /b %ERRORLEVEL%
'''
    (w/'launch.cmd').write_text(launch,encoding='ascii')
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('DBG_','WP08','UPS_','M005_E4_','M005_E5_'))}
    over={'TEMP':str(w/'temp'),'TMP':str(w/'temp'),'OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1','M005_E4_TRACE':str(w/'trace.csv')}
    env.update(over)
    write(w/'run_config.json',{'id':name,'deck':deck,'attempt':len(attempts)+1,'utc':datetime.now(timezone.utc).isoformat(),'timeout':600,'env':over,'input_hashes':manifest,'deck_sha':sha(w/'model.inp')})
    print('START',name,deck,flush=True)
    t=time.monotonic();rc,to=invoke(['cmd.exe','/d','/c','launch.cmd'],w,env,'launcher.log',600)
    sta=(w/'e5.sta').read_text(errors='replace') if (w/'e5.sta').exists() else ''
    out={'id':name,'deck':deck,'complete':rc==0 and not to and 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in sta,'exit':rc,'timeout':to,'wall_seconds':time.monotonic()-t,'sta_rows':[x for x in sta.splitlines() if re.match(r'^\s*\d+\s+\d+\s+',x)]}
    if (w/'e5.odb').exists() and not processes():
        before=sha(w/'e5.odb')
        (w/'extract.cmd').write_text('@echo off\ncall "'+ABAQUS+'" python extract_odb.py e5.odb native_fields.json\nexit /b %ERRORLEVEL%\n',encoding='ascii')
        erc,eto=invoke(['cmd.exe','/d','/c','extract.cmd'],w,env,'extract.log',120)
        out.update(extract_exit=erc,extract_timeout=eto,odb_unchanged=before==sha(w/'e5.odb'))
    out['remaining_processes']=processes();write(w/'summary.json',out)
    print(json.dumps(out),flush=True)
    if out['remaining_processes']:raise RuntimeError('Unfinished native process')
    if not out.get('odb_unchanged',False) or out.get('extract_exit')!=0:raise RuntimeError('Unreadable native output')
    return out
if __name__=='__main__':run(*sys.argv[1:])

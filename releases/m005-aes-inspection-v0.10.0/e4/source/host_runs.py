"""One owned, bounded native launch at a time; never overwrite an attempt."""
import argparse,csv,hashlib,json,os,re,shutil,subprocess,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parent
RUNTIME=Path('F:/M005_E4_runtime_20260929')
ABAQUS=r'C:\Program Files\SIMULIA\Commands\abaqus.bat'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2),encoding='utf-8')
def processes():
    p=subprocess.run(['powershell.exe','-NoProfile','-Command',
       "@(Get-CimInstance Win32_Process | Where-Object {$_.Name -match '^(standard|explicit|pre|SMASimUtility)(\\.exe)?$'} | Select-Object Name,ProcessId) | ConvertTo-Json -Compress"],
       capture_output=True,text=True,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW,check=True)
    return json.loads(p.stdout) if p.stdout.strip() else []
def invoke(cmd,work,env,log,timeout):
    with (work/log).open('wb') as f:
        p=subprocess.Popen(cmd,cwd=work,env=env,stdout=f,stderr=subprocess.STDOUT,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        write(work/(log+'.pid.json'),{'pid':p.pid,'command':cmd,'utc':datetime.now(timezone.utc).isoformat()})
        try:return p.wait(timeout=timeout),False
        except subprocess.TimeoutExpired:
            k=subprocess.run(['taskkill.exe','/PID',str(p.pid),'/T','/F'],capture_output=True,timeout=30,
                             creationflags=subprocess.CREATE_NO_WINDOW)
            (work/(log+'.termination.log')).write_bytes(k.stdout+k.stderr)
            return p.wait(timeout=30),True

def run(name,deck):
    cfg=json.loads((ROOT/'config.json').read_text())
    assert not processes(),'Existing solver; STOP'
    assert (ROOT/'decks_v2'/(deck+'.inp')).is_file()
    attempts=list(RUNTIME.glob('*/run_config.json')) if RUNTIME.exists() else []
    assert len(attempts)<cfg['host_budget'],'Budget exhausted'
    builtin='BUILTIN' in deck
    if not builtin:
        q=json.loads((ROOT/'results/qualification.json').read_text())
        assert q['pass'] and q['core_sha256']==sha(ROOT/'src/j2core.for'),'Qualification absent/stale'
    work=RUNTIME/name;work.mkdir(parents=True,exist_ok=False)
    for sub in ['temp','scratch']:(work/sub).mkdir()
    shutil.copy2(ROOT/'decks_v2'/(deck+'.inp'),work/'model.inp')
    shutil.copy2(ROOT/'extract_odb.py',work/'extract_odb.py')
    if not builtin:
        (work/'umat_all.for').write_bytes((ROOT/'src/umat.for').read_bytes()+b'\n'+(ROOT/'src/j2core.for').read_bytes())
    launch='''@echo off
setlocal
call "C:\\Program Files (x86)\\Microsoft Visual Studio\\2017\\Professional\\VC\\Auxiliary\\Build\\vcvars64.bat" > vcvars.log 2>&1
if errorlevel 1 exit /b 10
call "C:\\Program Files (x86)\\Intel\\oneAPI\\setvars.bat" intel64 > oneapi.log 2>&1
if errorlevel 1 exit /b 11
set "MSVC2017_X64_LIB=C:\\Program Files (x86)\\Microsoft Visual Studio\\2017\\Professional\\VC\\Tools\\MSVC\\14.16.27023\\lib\\x64"
set "LIB=%MSVC2017_X64_LIB%;%LIB%"
set "LIBPATH=%MSVC2017_X64_LIB%;%LIBPATH%"
call "'''+ABAQUS+'" job=e4 input=model.inp '+('' if builtin else 'user=umat_all.for ')+'''cpus=1 mp_mode=threads scratch="%CD%\\scratch" interactive > abaqus_console.log 2>&1
exit /b %ERRORLEVEL%
'''
    (work/'launch.cmd').write_text(launch,encoding='ascii')
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('DBG_','WP08','UPS_','M005_E4_'))}
    over={'TEMP':str(work/'temp'),'TMP':str(work/'temp'),'OMP_NUM_THREADS':'1',
          'MKL_NUM_THREADS':'1','M005_E4_TRACE':str(work/'trace.csv')}
    env.update(over)
    inputs=[ROOT/'PROTOCOL.md',ROOT/'config.json',ROOT/'src/j2core.for',ROOT/'src/umat.for',
            ROOT/'host_runs.py',ROOT/'extract_odb.py',work/'model.inp',work/'launch.cmd']
    info={'id':name,'deck':deck,'builtin':builtin,'utc':datetime.now(timezone.utc).isoformat(),
          'timeout_seconds':cfg['host_timeout_seconds'],'attempt_number':len(attempts)+1,
          'environment':over,'input_hashes':{str(p):sha(p) for p in inputs}}
    write(work/'run_config.json',info)
    print('START',name,deck,flush=True)
    t=time.monotonic();rc,to=invoke(['cmd.exe','/d','/c','launch.cmd'],work,env,'launcher.log',cfg['host_timeout_seconds'])
    sta=(work/'e4.sta').read_text(errors='replace') if (work/'e4.sta').exists() else ''
    good=rc==0 and not to and 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in sta
    out={'id':name,'deck':deck,'native_complete':good,'exit_code':rc,'timeout':to,
         'wall_seconds':time.monotonic()-t,'sta_rows':[s for s in sta.splitlines() if re.match(r'^\s*\d+\s+\d+\s+',s)]}
    if good:
        (work/'extract.cmd').write_text('@echo off\ncall "'+ABAQUS+'" python extract_odb.py e4.odb native_fields.json\nexit /b %ERRORLEVEL%\n',encoding='ascii')
        erc,eto=invoke(['cmd.exe','/d','/c','extract.cmd'],work,env,'extract.log',120)
        out.update(extract_exit=erc,extract_timeout=eto,fields_available=(work/'native_fields.json').is_file())
        if not builtin:
            trace=work/'trace.csv'
            out['trace_available']=trace.is_file() and trace.stat().st_size>100
            if out['trace_available']:
                rows=list(csv.reader(trace.open()))
                out['trace_rows']=len(rows)
                out['trace_column_counts']=sorted(set(map(len,rows)))
                out['rejection_call_records']=sum(int(r[7])==1 for r in rows)
                out['private_use_call_records']=sum(int(r[7])==2 for r in rows)
    out['remaining_processes']=processes()
    write(work/'summary.json',out)
    records=[{'path':str(p.relative_to(work)),'bytes':p.stat().st_size,'sha256':sha(p)} for p in work.rglob('*') if p.is_file()]
    write(work/'output_manifest.json',records)
    print(json.dumps(out),flush=True)
    assert good and out.get('extract_exit')==0 and out.get('fields_available') and not out['remaining_processes'],'Native admission failed'
    if not builtin:assert out.get('trace_available') and out['trace_column_counts']==[55],'Trace admission failed'

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('id');a.add_argument('deck');x=a.parse_args();run(x.id,x.deck)

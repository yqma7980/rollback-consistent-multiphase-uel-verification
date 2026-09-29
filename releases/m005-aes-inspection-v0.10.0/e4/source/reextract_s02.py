import os,shutil
from host_runs import ROOT,RUNTIME,ABAQUS,invoke,sha,write
work=RUNTIME/'S02'
before=sha(work/'e4.odb')
shutil.copy2(ROOT/'extract_odb.py',work/'extract_odb_v3.py')
(work/'extract_v3.cmd').write_text('@echo off\ncall "'+ABAQUS+'" python extract_odb_v3.py e4.odb native_fields_v3.json\nexit /b %ERRORLEVEL%\n',encoding='ascii')
rc,to=invoke(['cmd.exe','/d','/c','extract_v3.cmd'],work,os.environ.copy(),'extract_v3.log',120)
write(work/'extraction_repair.json',{'exit':rc,'timeout':to,'odb_sha256_before':before,
  'odb_sha256_after':sha(work/'e4.odb'),'script_sha256':sha(work/'extract_odb_v3.py'),
  'output':'native_fields_v3.json','output_sha256':sha(work/'native_fields_v3.json')})
assert rc==0 and not to and before==sha(work/'e4.odb')
print('STATE_OUTPUT_EXTRACTION_REPAIRED; no solver rerun')

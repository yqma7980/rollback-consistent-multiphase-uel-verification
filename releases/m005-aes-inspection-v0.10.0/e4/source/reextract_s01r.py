import os,shutil
from host_runs import ROOT,RUNTIME,ABAQUS,invoke,sha,write
work=RUNTIME/'S01R'
assert (work/'summary.json').is_file()
before=sha(work/'e4.odb')
shutil.copy2(ROOT/'extract_odb.py',work/'extract_odb_v2.py')
(work/'extract_v2.cmd').write_text('@echo off\ncall "'+ABAQUS+'" python extract_odb_v2.py e4.odb native_fields_v2.json\nexit /b %ERRORLEVEL%\n',encoding='ascii')
rc,to=invoke(['cmd.exe','/d','/c','extract_v2.cmd'],work,os.environ.copy(),'extract_v2.log',120)
write(work/'extraction_repair.json',{'exit':rc,'timeout':to,'odb_sha256_before':before,
  'odb_sha256_after':sha(work/'e4.odb'),'script_sha256':sha(work/'extract_odb_v2.py'),
  'output':'native_fields_v2.json','output_sha256':sha(work/'native_fields_v2.json')})
assert rc==0 and not to and before==sha(work/'e4.odb')
print('READ_ONLY_EXTRACTION_REPAIRED; no solver rerun')

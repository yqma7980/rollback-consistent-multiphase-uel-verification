@echo off
call "C:\Program Files\SIMULIA\Commands\abaqus.bat" python extract_odb_v2.py e4.odb native_fields_v2.json
exit /b %ERRORLEVEL%

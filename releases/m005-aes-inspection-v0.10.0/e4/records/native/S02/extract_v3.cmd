@echo off
call "C:\Program Files\SIMULIA\Commands\abaqus.bat" python extract_odb_v3.py e4.odb native_fields_v3.json
exit /b %ERRORLEVEL%

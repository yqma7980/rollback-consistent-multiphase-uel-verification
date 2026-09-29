@echo off
call "C:\Program Files\SIMULIA\Commands\abaqus.bat" python extract_odb.py e5.odb native_fields.json
exit /b %ERRORLEVEL%

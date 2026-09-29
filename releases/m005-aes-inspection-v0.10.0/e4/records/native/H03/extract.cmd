@echo off
call "C:\Program Files\SIMULIA\Commands\abaqus.bat" python extract_odb.py e4.odb native_fields.json
exit /b %ERRORLEVEL%

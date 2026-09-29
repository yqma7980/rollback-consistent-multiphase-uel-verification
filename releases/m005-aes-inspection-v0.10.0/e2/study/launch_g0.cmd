@echo off
setlocal
call "C:\Program Files (x86)\Microsoft Visual Studio\2017\Professional\VC\Auxiliary\Build\vcvars64.bat" > vcvars.log 2>&1
if errorlevel 1 exit /b 10
call "C:\Program Files (x86)\Intel\oneAPI\setvars.bat" intel64 > oneapi.log 2>&1
if errorlevel 1 exit /b 11
set "MSVC2017_X64_LIB=C:\Program Files (x86)\Microsoft Visual Studio\2017\Professional\VC\Tools\MSVC\14.16.27023\lib\x64"
set "LIB=%MSVC2017_X64_LIB%;%LIB%"
set "LIBPATH=%MSVC2017_X64_LIB%;%LIBPATH%"
where ifort > tool_paths.log 2>&1
where link >> tool_paths.log 2>&1
ifort /QV >> tool_paths.log 2>&1
call "C:\Program Files\SIMULIA\Commands\abaqus.bat" job=e2g0 input=model.inp user=uel.for cpus=1 mp_mode=threads scratch="%CD%\scratch" %1 interactive > abaqus_console.log 2>&1
set "RC=%ERRORLEVEL%"
echo %RC% > runner_exit_code.txt
exit /b %RC%

@echo off
setlocal
call "C:\Program Files (x86)\Microsoft Visual Studio\2017\Professional\VC\Auxiliary\Build\vcvars64.bat" > vcvars.log 2>&1
if errorlevel 1 exit /b 10
call "C:\Program Files (x86)\Intel\oneAPI\setvars.bat" intel64 > oneapi.log 2>&1
if errorlevel 1 exit /b 11
set "MSVC2017_X64_LIB=C:\Program Files (x86)\Microsoft Visual Studio\2017\Professional\VC\Tools\MSVC\14.16.27023\lib\x64"
set "LIB=%MSVC2017_X64_LIB%;%LIB%"
set "LIBPATH=%MSVC2017_X64_LIB%;%LIBPATH%"
call "C:\Program Files\SIMULIA\Commands\abaqus.bat" job=e4 input=model.inp user=umat_all.for cpus=1 mp_mode=threads scratch="%CD%\scratch" interactive > abaqus_console.log 2>&1
exit /b %ERRORLEVEL%

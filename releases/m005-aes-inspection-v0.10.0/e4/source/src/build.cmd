@echo off
setlocal
call "C:\Program Files (x86)\Microsoft Visual Studio\2017\Professional\VC\Auxiliary\Build\vcvars64.bat" > vcvars.log 2>&1
if errorlevel 1 exit /b 10
call "C:\Program Files (x86)\Intel\oneAPI\setvars.bat" intel64 > oneapi.log 2>&1
if errorlevel 1 exit /b 11
ifort /nologo /Od /fp:strict /traceback /check:bounds /extend-source:132 j2core.for evaluate.f90 /exe:evaluate.exe > build.log 2>&1
exit /b %ERRORLEVEL%

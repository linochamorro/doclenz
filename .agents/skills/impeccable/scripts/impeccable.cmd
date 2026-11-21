@echo off
setlocal
set "skill_dir=%~dp0.."
set "version="
if exist "%~dp0VERSION" set /p version=<"%~dp0VERSION"

set "run="
if defined IMPECCABLE_BIN if exist "%IMPECCABLE_BIN%" set "run=%IMPECCABLE_BIN%"
if defined run goto probe

set "arch=x64"
if /I "%PROCESSOR_ARCHITECTURE%"=="ARM64" set "arch=arm64"
set "sibling=%~dp0bin\windows-%arch%\impeccable.exe"
if exist "%sibling%" set "run=%sibling%"
if defined run goto probe

if not defined IMPECCABLE_HOME set "IMPECCABLE_HOME=%USERPROFILE%\.impeccable"
set "cached=%IMPECCABLE_HOME%\bin\%version%\impeccable.exe"
if exist "%cached%" set "run=%cached%"
if defined run goto probe

echo impeccable: engine %version% no disponible. Configura IMPECCABLE_BIN o instala el binario versionado con autorizacion explicita. 1>&2
exit /b 127

:probe
set "probe_tmp=%TEMP%\impeccable-probe-%RANDOM%%RANDOM%.txt"
"%run%" engine-probe >"%probe_tmp%" 2>nul
if errorlevel 1 goto invalid
findstr /b /c:"impeccable-engine" "%probe_tmp%" >nul 2>nul
if errorlevel 1 goto invalid
del "%probe_tmp%" >nul 2>nul
set "IMPECCABLE_SKILL_DIR=%skill_dir%"
"%run%" %*
exit /b %ERRORLEVEL%

:invalid
del "%probe_tmp%" >nul 2>nul
echo impeccable: el binario configurado no supera engine-probe; ejecucion rechazada. 1>&2
exit /b 127

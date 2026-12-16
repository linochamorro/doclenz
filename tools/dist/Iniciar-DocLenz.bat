@echo off
setlocal EnableExtensions
for %%I in ("%~dp0..\..") do set "APP_ROOT=%%~fI"
set "BACKEND_DIR=%APP_ROOT%\backend"
set "PYTHON_EXE=%BACKEND_DIR%\.venv\Scripts\python.exe"
set "DOCLENZ_MANAGED_RESTART=1"
set "DOCLENZ_APP_ROOT=%APP_ROOT%"
set "NO_BROWSER=0"
:parse_args
if "%~1"=="" goto args_done
if /I "%~1"=="--no-browser" set "NO_BROWSER=1"
shift
goto parse_args
:args_done
if not defined DOCLENZ_PORT set "DOCLENZ_PORT=8000"
if "%DOCLENZ_PORT%"=="" set "DOCLENZ_PORT=8000"
if not exist "%PYTHON_EXE%" (
  echo No se encontro la instalacion de DocLenz en esta carpeta.
  exit /b 1
)
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:%DOCLENZ_PORT%/api/v1/health' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }"
if errorlevel 1 goto start_server
if "%NO_BROWSER%"=="0" start "" "http://127.0.0.1:%DOCLENZ_PORT%"
exit /b 0
:start_server
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "Start-Process -FilePath $env:PYTHON_EXE -ArgumentList '-m','uvicorn','app.main:app','--host','127.0.0.1','--port','%DOCLENZ_PORT%' -WorkingDirectory $env:BACKEND_DIR -WindowStyle Minimized"
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$deadline = (Get-Date).AddSeconds(90); while ((Get-Date) -lt $deadline) { try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:%DOCLENZ_PORT%/api/v1/health' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200) { exit 0 } } catch { }; Start-Sleep -Milliseconds 500 }; exit 1"
if errorlevel 1 (
  echo DocLenz no respondio en http://127.0.0.1:%DOCLENZ_PORT%.
  exit /b 1
)
if "%NO_BROWSER%"=="0" start "" "http://127.0.0.1:%DOCLENZ_PORT%"
exit /b 0

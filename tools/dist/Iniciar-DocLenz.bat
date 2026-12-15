@echo off
setlocal EnableExtensions
for %%I in ("%~dp0..\..") do set "APP_ROOT=%%~fI"
set "BACKEND_DIR=%APP_ROOT%\backend"
set "PYTHON_EXE=%BACKEND_DIR%\.venv\Scripts\python.exe"
set "DOCLENZ_MANAGED_RESTART=1"
set "DOCLENZ_APP_ROOT=%APP_ROOT%"
if not exist "%PYTHON_EXE%" (
  echo No se encontro la instalacion de DocLenz en esta carpeta.
  exit /b 1
)
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/api/v1/health' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }"
if errorlevel 1 goto start_server
start "" "http://127.0.0.1:8000"
exit /b 0
:start_server
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "Start-Process -FilePath $env:PYTHON_EXE -ArgumentList '-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000' -WorkingDirectory $env:BACKEND_DIR -WindowStyle Minimized"
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$deadline = (Get-Date).AddSeconds(90); while ((Get-Date) -lt $deadline) { try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/api/v1/health' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200) { exit 0 } } catch { }; Start-Sleep -Milliseconds 500 }; exit 1"
if errorlevel 1 (
  echo DocLenz no respondio en http://127.0.0.1:8000.
  exit /b 1
)
start "" "http://127.0.0.1:8000"
exit /b 0

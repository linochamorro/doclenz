@echo off
setlocal EnableExtensions
for %%I in ("%~dp0..\..") do set "APP_ROOT=%%~fI"
set "BACKEND_DIR=%APP_ROOT%\backend"
set "PYTHON_EXE=%BACKEND_DIR%\.venv\Scripts\python.exe"
set "DOCLENZ_MANAGED_RESTART=1"
set "DOCLENZ_APP_ROOT=%APP_ROOT%"
set "LOG_DIR=%APP_ROOT%\data\logs"
set "DOCLENZ_LOG_FILE=%LOG_DIR%\doclenz.log"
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
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"
powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command "try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:%DOCLENZ_PORT%/api/v1/health' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }"
if errorlevel 1 goto start_server
if "%NO_BROWSER%"=="0" start "" "http://127.0.0.1:%DOCLENZ_PORT%"
exit /b 0
:start_server
powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command "$logDir = Join-Path $env:APP_ROOT 'data\logs'; if (-not (Test-Path -LiteralPath $logDir -PathType Container)) { New-Item -ItemType Directory -Path $logDir -Force | Out-Null }; if ((Test-Path -LiteralPath $env:DOCLENZ_LOG_FILE) -and ((Get-Item -LiteralPath $env:DOCLENZ_LOG_FILE).Length -gt 5242880)) { Remove-Item -LiteralPath $env:DOCLENZ_LOG_FILE -Force }; $q = [char]34; $argv = @('-m','uvicorn','app.main:app','--host','127.0.0.1','--port','%DOCLENZ_PORT%'); $line = ($argv | ForEach-Object { $q + $_ + $q }) -join ' '; $inner = $q + $env:PYTHON_EXE + $q + ' ' + $line + ' >> ' + $q + $env:DOCLENZ_LOG_FILE + $q + ' 2>&1'; Start-Process -FilePath 'cmd.exe' -ArgumentList '/d','/c',($q + $inner + $q) -WorkingDirectory $env:BACKEND_DIR -WindowStyle Hidden"
powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command "$deadline = (Get-Date).AddSeconds(90); while ((Get-Date) -lt $deadline) { try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:%DOCLENZ_PORT%/api/v1/health' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200) { exit 0 } } catch { }; Start-Sleep -Milliseconds 500 }; exit 1"
if errorlevel 1 (
  echo DocLenz no respondio en http://127.0.0.1:%DOCLENZ_PORT%.
  exit /b 1
)
if "%NO_BROWSER%"=="0" start "" "http://127.0.0.1:%DOCLENZ_PORT%"
exit /b 0

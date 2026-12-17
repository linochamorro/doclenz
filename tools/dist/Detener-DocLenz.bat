@echo off
setlocal EnableExtensions
for %%I in ("%~dp0..\..") do set "APP_ROOT=%%~fI"
if exist "%~dp0backend\" for %%I in ("%~dp0.") do set "APP_ROOT=%%~fI"
set "VENV_DIR=%APP_ROOT%\backend\.venv"
powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command "$venv = [System.IO.Path]::GetFullPath($env:VENV_DIR).TrimEnd([char]92, [char]47) + [char]92; $stopped = 0; foreach ($p in @(Get-CimInstance Win32_Process | Where-Object { $_.Name -ieq 'python.exe' })) { try { $raw = [string]$p.ExecutablePath } catch { continue }; if ([string]::IsNullOrWhiteSpace($raw)) { continue }; try { $exe = [System.IO.Path]::GetFullPath($raw) } catch { continue }; if ($exe.StartsWith($venv, [System.StringComparison]::OrdinalIgnoreCase)) { Stop-Process -Id ([int]$p.ProcessId) -Force -ErrorAction SilentlyContinue; $stopped++ } }; if ($stopped -gt 0) { Write-Host ('DocLenz detenido (' + $stopped + ' proceso(s)).') } else { Write-Host 'DocLenz no estaba en ejecucion.' }; exit 0"
exit /b 0

@echo off
setlocal EnableExtensions
powershell.exe -NoProfile -ExecutionPolicy Bypass -STA -File "%~dp0scripts\install-doclenz.ps1"
set "EXIT_CODE=%ERRORLEVEL%"
if not "%EXIT_CODE%"=="0" (
  echo.
  echo La instalacion no se completo. Codigo: %EXIT_CODE%
  pause
  exit /b %EXIT_CODE%
)
echo.
echo Instalacion completada.
pause
exit /b 0

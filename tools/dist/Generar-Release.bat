@echo off
setlocal EnableExtensions
for %%I in ("%~dp0..\..") do set "PROJECT_ROOT=%%~fI"
cd /d "%PROJECT_ROOT%"
set "DEFAULT_VERSION="
if exist "%PROJECT_ROOT%\VERSION" set /p "DEFAULT_VERSION="<"%PROJECT_ROOT%\VERSION%"
set "VER="
set /p "VER=Version a generar [%DEFAULT_VERSION%]: "
if "%VER%"=="" set "VER=%DEFAULT_VERSION%"
if "%VER%"=="" (
  echo No se indico una version y no se encontro VERSION.
  pause
  exit /b 1
)
echo Generando paquetes de DocLenz v%VER%...
uv run --project backend python tools/scripts/build-release.py --version "%VER%"
if errorlevel 1 (
  echo.
  echo La generacion de la release fallo.
  pause
  exit /b 1
)
if not exist "%PROJECT_ROOT%\dist-releases" (
  echo No se encontro la carpeta dist-releases.
  pause
  exit /b 1
)
start "" explorer.exe "%PROJECT_ROOT%\dist-releases"
echo Paquetes generados en dist-releases.
exit /b 0

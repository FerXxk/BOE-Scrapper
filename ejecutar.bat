@echo off
rem ============================================================
rem  BOE-Scrapper: doble clic para buscar y abrir el informe.
rem  La primera vez prepara el entorno (tarda un par de minutos).
rem  Opciones extra, por ejemplo:  ejecutar.bat --dias 7
rem ============================================================
chcp 65001 >nul
cd /d "%~dp0"

rem --- Buscar Python (el lanzador "py" o "python"; el acceso directo de la Tienda no vale)
set "PY="
py -3 -c "import sys" >nul 2>nul && set "PY=py -3"
if not defined PY python -c "import sys" >nul 2>nul && set "PY=python"
if not defined PY (
    echo.
    echo  No se ha encontrado Python.
    echo  Instalalo desde https://www.python.org/downloads/ y, en la primera
    echo  pantalla del instalador, marca la casilla "Add python.exe to PATH".
    echo  Despues vuelve a hacer doble clic en este archivo.
    echo.
    pause
    exit /b 1
)

rem --- Entorno propio del proyecto (carpeta .venv), solo la primera vez
if not exist ".venv\Scripts\python.exe" (
    echo  Preparando el entorno por primera vez, espera un poco...
    %PY% -m venv .venv || goto error
)
echo  Comprobando dependencias...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements.txt || goto error

rem --- Buscar y abrir el informe
echo.
".venv\Scripts\python.exe" main.py --abrir %*
if errorlevel 1 goto error
echo.
echo  Listo. El informe se ha abierto en el navegador y esta en la carpeta "informes".
echo.
pause
exit /b 0

:error
echo.
echo  Algo ha fallado. Copia el mensaje de arriba y pasaselo a quien te ayude
echo  (o a una IA) para ver que ocurre.
echo.
pause
exit /b 1

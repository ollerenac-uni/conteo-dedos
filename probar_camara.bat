@echo off
rem Prueba las camaras de la computadora con doble clic y dice cual usar.
rem Usa el entorno .venv de esta carpeta si existe; si no, el Python
rem que dejo listo el preparador:
rem   https://ollerenac-uni.github.io/vision-por-computadora/
rem
rem Nota: se guarda el COMANDO que arranca Python, nunca una ruta leida
rem de la salida de otro programa. Asi funciona aunque el nombre de
rem usuario o la carpeta tengan tildes y sin importar el idioma de Windows.
setlocal EnableExtensions
cd /d "%~dp0"
set "SCRIPT=probar_camara.py"
set "PYCMD="
set "PY312=%LocalAppData%\Programs\Python\Python312\python.exe"

if not exist "%SCRIPT%" goto sin_extraer
if not exist "models\" goto sin_extraer

if exist ".venv\Scripts\python.exe" set "PYCMD=.venv\Scripts\python.exe"
if not defined PYCMD for %%V in (3.12 3.13 3.11 3.10) do call :probar_py %%V
if not defined PYCMD call :probar_python
if not defined PYCMD call :probar_carpeta
if not defined PYCMD goto sin_python

echo Probando las camaras. Tarda cerca de un minuto. Mira hacia la camara...
echo.
%PYCMD% %SCRIPT% %*
if errorlevel 1 goto fallo
echo.
pause
exit /b 0

:probar_py
if defined PYCMD exit /b 0
py -%1 -c "import mediapipe" >nul 2>&1
if not errorlevel 1 set "PYCMD=py -%1"
exit /b 0

:probar_python
python -c "import mediapipe" >nul 2>&1
if not errorlevel 1 set "PYCMD=python"
exit /b 0

:probar_carpeta
if not exist "%PY312%" exit /b 0
"%PY312%" -c "import mediapipe" >nul 2>&1
if not errorlevel 1 set PYCMD="%PY312%"
exit /b 0

:sin_extraer
echo.
echo No encuentro los archivos del experimento junto a este correr.bat.
echo Seguramente se abrio desde dentro del ZIP, sin extraerlo.
echo.
echo Cierra esta ventana, haz clic derecho sobre el ZIP, elige
echo "Extraer todo..." y abre el correr.bat de la carpeta extraida.
echo.
pause
exit /b 1

:sin_python
echo.
echo No encontre Python con MediaPipe en esta computadora.
echo Primero corre el preparador, una sola vez:
echo   https://ollerenac-uni.github.io/vision-por-computadora/
echo.
pause
exit /b 1

:fallo
echo.
echo El programa termino con un error. El mensaje esta arriba.
echo Se uso el comando: %PYCMD%
echo Si necesitas ayuda, toma una foto de esta ventana completa.
echo.
pause
exit /b 1

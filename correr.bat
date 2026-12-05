@echo off
rem Corre el experimento con doble clic.
rem Usa el entorno .venv de esta carpeta si existe; si no, el Python
rem que dejo listo el preparador:
rem   https://ollerenac-uni.github.io/vision-por-computadora/
setlocal EnableExtensions
cd /d "%~dp0"
set "SCRIPT=hand_number.py"
set "PYCMD="

if exist ".venv\Scripts\python.exe" set "PYCMD=.venv\Scripts\python.exe"
if not defined PYCMD for %%V in (3.12 3.13 3.11 3.10) do call :probar "py -%%V"
if not defined PYCMD call :probar "python"
if not defined PYCMD goto sin_python

echo Abriendo la camara... Para salir, presiona q sobre la ventana del video.
%PYCMD% %SCRIPT% %*
if errorlevel 1 pause
exit /b

:probar
if defined PYCMD exit /b 0
%~1 -c "import mediapipe" >nul 2>&1
if errorlevel 1 exit /b 0
set "PYCMD=%~1"
exit /b 0

:sin_python
echo.
echo No encontre Python con MediaPipe en esta computadora.
echo Primero corre el preparador, una sola vez:
echo   https://ollerenac-uni.github.io/vision-por-computadora/
echo.
pause
exit /b 1

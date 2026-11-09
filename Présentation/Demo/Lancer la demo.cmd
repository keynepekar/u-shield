@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.15 -m venv .venv --without-pip
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" demo.py %*
if errorlevel 1 goto failed
exit /b 0
:failed
echo Impossible de lancer la demo. Verifie que Python 3.15 est installe.
pause
exit /b 1


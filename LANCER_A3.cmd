@echo off
setlocal
cd /d "%~dp0"
title A3 NEXUS Flow 5.2
if not exist "lancer.py" goto missing
py -3.12 -c "import struct,sys;sys.exit(struct.calcsize('P')!=8)" >nul 2>&1
if errorlevel 1 goto pathpython
py -3.12 lancer.py
goto done
:pathpython
python -c "import sys,struct;sys.exit(sys.version_info[:2]!=(3,12) or struct.calcsize('P')!=8)" >nul 2>&1
if errorlevel 1 goto needpython
python lancer.py
:done
if not errorlevel 1 exit /b 0
echo Le lancement a echoue. Conservez le message ci-dessus.
pause
exit /b 1
:needpython
echo Installez Python 3.12 x64 depuis python.org et cochez Add Python to PATH.
pause
exit /b 1
:missing
echo Utilisez Extraire tout et lancez le programme depuis le dossier extrait.
pause
exit /b 1

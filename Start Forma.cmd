@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto packages
where py >nul 2>nul
if errorlevel 1 goto try_python
py -3 -m venv .venv
if errorlevel 1 goto error
goto packages
:try_python
python -m venv .venv
if errorlevel 1 goto error
:packages
if exist ".venv\forma-installed" goto start
".venv\Scripts\python.exe" -m pip install -r backend\requirements.txt
if errorlevel 1 goto error
echo ready > ".venv\forma-installed"
:start
".venv\Scripts\python.exe" backend\server.py --open
if errorlevel 1 goto error
exit /b 0
:error
echo Forma could not start. Check Python 3.12 or newer, your internet connection and the message above.
pause
exit /b 1

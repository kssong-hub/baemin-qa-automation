@echo off
setlocal
cd /d "%~dp0"
if not exist requirements.txt goto fail
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip check
if errorlevel 1 goto fail
echo SETUP COMPLETED
exit /b 0
:fail
echo SETUP FAILED. Check Python, requirements.txt and internet access.
pause
exit /b 1

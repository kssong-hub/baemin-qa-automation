@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    call setup.bat
    if errorlevel 1 exit /b 1
)
if not exist reports mkdir reports
".venv\Scripts\python.exe" -m pytest --cov=app --cov-branch --cov-report=term-missing --cov-report=html:reports/coverage --junitxml=reports/junit.xml
set "RC=%ERRORLEVEL%"
echo Test exit code: %RC%
pause
exit /b %RC%

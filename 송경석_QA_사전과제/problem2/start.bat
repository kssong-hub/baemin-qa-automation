@echo off
setlocal
cd /d "%~dp0"
:menu
cls
echo ==========================================
echo B-MART QA AUTOMATION - Problem 2
echo ==========================================
echo [1] Setup Environment
echo [2] Run All Tests
echo [3] Run Stock API Tests
echo [4] Run Order API Tests
echo [5] Run Cancel API Tests
echo [6] Run Concurrency Tests
echo [7] Generate Coverage Report
echo [8] Start Mock API Server
echo [0] Exit
choice /c 123456780 /n /m "Select an option: "
if errorlevel 9 exit /b 0
if errorlevel 8 goto server
if errorlevel 7 goto all
if errorlevel 6 goto concurrency
if errorlevel 5 goto cancel
if errorlevel 4 goto order
if errorlevel 3 goto stock
if errorlevel 2 goto all
if errorlevel 1 goto setup
goto menu
:setup
call setup.bat
pause
goto menu
:all
call run_tests.bat
goto menu
:server
call run_server.bat
goto menu
:stock
set "TEST=tests/test_stock_api.py"
goto selected
:order
set "TEST=tests/test_order_api.py"
goto selected
:cancel
set "TEST=tests/test_cancel_api.py"
goto selected
:concurrency
set "TEST=tests/test_concurrency.py"
:selected
if not exist ".venv\Scripts\python.exe" (
    call setup.bat
    if errorlevel 1 goto menu
)
".venv\Scripts\python.exe" -m pytest "%TEST%"
echo Test exit code: %ERRORLEVEL%
pause
goto menu

@echo off
setlocal
echo ============================================
echo   FF Nexus - Windows Environment Setup
echo ============================================

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    exit /b 1
)

if not exist "venv" (
    echo Creating Python virtual environment in venv\ ...
    python -m venv venv
    if errorlevel 1 exit /b 1
)

echo Activating virtual environment and installing dependencies...
call venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install requirements.
    exit /b 1
)

echo.
echo Setup complete! Run start.bat to launch FF Nexus or test.bat to run tests.
endlocal

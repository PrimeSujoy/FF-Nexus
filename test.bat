@echo off
setlocal
echo ============================================
echo   FF Nexus - Automated Test Suite
echo ============================================

if exist "venv\Scripts\python.exe" (
    set PY_EXE=venv\Scripts\python.exe
) else if exist ".venv\Scripts\python.exe" (
    set PY_EXE=.venv\Scripts\python.exe
) else (
    echo [ERROR] Virtual environment not found. Run setup.bat first.
    exit /b 1
)

"%PY_EXE%" -m pytest -v
if errorlevel 1 (
    echo [ERROR] One or more tests failed.
    exit /b 1
)

echo.
echo All automated tests passed!
endlocal

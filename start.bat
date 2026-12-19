@echo off
setlocal
echo ============================================
echo   Starting FF Nexus (Streamlit Dashboard)
echo ============================================

if exist "venv\Scripts\python.exe" (
    set PY_EXE=venv\Scripts\python.exe
) else if exist ".venv\Scripts\python.exe" (
    set PY_EXE=.venv\Scripts\python.exe
) else (
    echo [WARN] No virtual environment found. Running setup.bat first...
    call setup.bat
    if errorlevel 1 exit /b 1
    set PY_EXE=venv\Scripts\python.exe
)

"%PY_EXE%" -m streamlit run app.py --server.port=8501 --server.address=127.0.0.1
endlocal

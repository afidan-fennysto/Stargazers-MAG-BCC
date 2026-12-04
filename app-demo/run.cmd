@echo off
REM Starts the MH SmartOffer MVP and serves the demo page.
REM Usage (from the app-demo folder):  run.cmd
REM Then open http://127.0.0.1:8000   Stop with Ctrl+C.

cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo No virtual environment found. Run setup.cmd first.
    exit /b 1
)
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000

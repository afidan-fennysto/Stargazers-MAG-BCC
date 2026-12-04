@echo off
REM One-time setup: creates the virtual environment and installs the packages.
REM Usage (from the app-demo folder):  setup.cmd
REM Needs Python 3.11 or newer. If "python" is not found, use the full path to python.exe.
REM (.cmd files are used instead of .ps1 because PowerShell's execution policy can block .ps1 files.)

cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 (
        echo Could not create the virtual environment. Check that Python 3.11+ is installed.
        exit /b 1
    )
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
echo.
echo Done. Run run.cmd to start the demo, or test.cmd to run the tests.

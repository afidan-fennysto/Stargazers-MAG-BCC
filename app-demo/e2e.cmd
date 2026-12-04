@echo off
REM Optional browser test of the booking demo (needs Microsoft Edge and the playwright package).
REM First time only:  .venv\Scripts\python.exe -m pip install -r requirements-e2e.txt
REM Usage (from the app-demo folder):  e2e.cmd
REM Screenshots for the report are saved to out\screenshots\

cd /d "%~dp0"
".venv\Scripts\python.exe" -m pytest e2e -v -p no:cacheprovider

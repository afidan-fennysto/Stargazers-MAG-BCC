@echo off
REM Runs all automated tests.
REM Usage (from the app-demo folder):  test.cmd

cd /d "%~dp0"
".venv\Scripts\python.exe" -m pytest -v

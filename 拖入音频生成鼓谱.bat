@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
if "%~1"=="" (
  start "" ".venv\Scripts\pythonw.exe" gui.py
) else (
  "%PY%" drumscore.py "%~1"
  echo.
  pause
)

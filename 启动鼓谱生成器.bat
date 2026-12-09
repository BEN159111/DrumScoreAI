@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
  echo 找不到运行环境 .venv，请确认 DrumScoreAI 文件夹完整。
  pause
  exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" gui.py

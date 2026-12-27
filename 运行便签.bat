@echo off
cd /d "%~dp0"
python neon_notes.py
if errorlevel 1 (
  echo.
  echo 启动失败。请确认已安装 Python 3.10+ 并加入 PATH。
  pause
)

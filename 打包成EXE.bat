@echo off
cd /d "%~dp0"
python -m pip install --upgrade pip
python -m pip install pyinstaller
python -m PyInstaller --noconfirm --clean --onefile --windowed --name NEON_NOTES neon_notes.py
echo.
echo 打包完成后，程序位于 dist\NEON_NOTES.exe
pause

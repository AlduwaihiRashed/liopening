@echo off
cd /d "%~dp0"
py -3 --version >nul 2>&1
if not errorlevel 1 (
  py -3 app.py
  goto end
)
python --version >nul 2>&1
if not errorlevel 1 (
  python app.py
  goto end
)
echo Python is missing. Get it free from https://www.python.org/downloads/
echo Then open this file again.
:end
pause

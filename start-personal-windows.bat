@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"
py -3 -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>nul
if not errorlevel 1 (
  py -3 personal_start.py %*
  exit /b !errorlevel!
)
python -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>nul
if not errorlevel 1 (
  python personal_start.py %*
  exit /b !errorlevel!
)
echo Python 3.11 or newer is required. Install it from https://www.python.org/downloads/windows/
pause
exit /b 1

@echo off
setlocal
cd /d "%~dp0"
py -3 -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1
if not errorlevel 1 (
    py -3 -B desk.py %*
    exit /b
)
python -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1
if not errorlevel 1 (
    python -B desk.py %*
    exit /b
)
echo Install Python 3.9 or later from python.org. Then open the launcher again.
pause
exit /b 1

@echo off
cd /d "%~dp0"
title SoulSync - Mental Health Companion
echo.
echo SoulSync - local demo setup
echo -----------------------
where py >nul 2>nul
if %errorlevel%==0 (
  set "PY=py -3"
) else (
  set "PY=python"
)
if not exist ".venv\Scripts\python.exe" (
  %PY% -m venv .venv
  if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -m pip install -r backend\requirements.txt
if errorlevel 1 goto fail
echo Starting SoulSync at http://localhost:5000 ...
".venv\Scripts\python.exe" start.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo.
echo Setup failed. Install Python 3.10+ from python.org and ensure internet access for the initial dependency installation.
pause
exit /b 1

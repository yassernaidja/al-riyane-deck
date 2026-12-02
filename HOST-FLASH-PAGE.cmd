@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
  py -3 scripts\serve_web.py --open
  if errorlevel 1 pause
  exit /b
)
python scripts\serve_web.py --open
if errorlevel 1 pause

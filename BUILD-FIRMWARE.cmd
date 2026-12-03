@echo off
setlocal
cd /d "%~dp0"
title Al-Riyane Deck - Yasser Naidja - Build firmware and installer
if not exist "scripts\prepare_installer.py" (
  echo.
  echo This file was opened from inside the downloaded zip.
  echo Right-click the zip, choose Extract All, open the new folder, and run this file there.
  pause
  exit /b 1
)
echo.
echo Al-Riyane Deck firmware build
echo The first run downloads the ESP32 compiler. That file is large.
echo Progress can stay near 0%% for several minutes on a slow connection.
echo This window is working as long as it stays open. It does not flash a board.
echo.
where py >nul 2>nul
if not errorlevel 1 (
  py -3 scripts\prepare_installer.py --serve
  if errorlevel 1 goto fail
  exit /b 0
)
where python >nul 2>nul
if not errorlevel 1 (
  python scripts\prepare_installer.py --serve
  if errorlevel 1 goto fail
  exit /b 0
)
echo Install Python 3.11 or newer, then run this file again.
echo Python 3.12 is used by the GitHub build. Internet access is required.
pause
exit /b 1
:fail
echo.
echo Build failed. Read the error above or .build\prepare-installer.log.
echo No firmware is flashed automatically. No placeholder binary is generated.
pause
exit /b 1

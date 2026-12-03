@echo off
setlocal
cd /d "%~dp0"
title Al-Riyane Deck - Yasser Naidja - Build release packages
if not exist "scripts\prepare_installer.py" (
  echo.
  echo This file was opened from inside the downloaded zip.
  echo Right-click the zip, choose Extract All, open the new folder, and run this file there.
  pause
  exit /b 1
)
where py >nul 2>nul
if not errorlevel 1 (
  py -3 scripts\prepare_installer.py --desktop
  if errorlevel 1 goto fail
  goto done
)
where python >nul 2>nul
if not errorlevel 1 (
  python scripts\prepare_installer.py --desktop
  if errorlevel 1 goto fail
  goto done
)
echo Install Python 3.11 or newer with Tcl/Tk. Python 3.12 is used by CI.
goto fail
:done
echo.
echo Firmware, website and portable Windows application built into dist.
pause
exit /b 0
:fail
echo.
echo Build failed. Review the error above and .build\prepare-installer.log.
pause
exit /b 1

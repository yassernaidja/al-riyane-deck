@echo off
setlocal
title Al-Riyane Deck Studio - Yasser Naidja
cd /d "%~dp0"
if exist "desktop\dist\AlRiyaneDeck\AlRiyaneDeck.exe" (
 start "" "desktop\dist\AlRiyaneDeck\AlRiyaneDeck.exe"
 exit /b 0
)
where py >nul 2>nul
if not errorlevel 1 (
 py -3 desktop\main.py
 if errorlevel 1 pause
 exit /b
)
where python >nul 2>nul
if not errorlevel 1 (
 python desktop\main.py
 if errorlevel 1 pause
 exit /b
)
echo Python was not found.
echo Install Python 3.11 or newer from python.org with Tcl/Tk enabled,
echo or download the built Windows app from your GitHub Actions artifacts.
echo The Studio source has no pip dependencies.
pause

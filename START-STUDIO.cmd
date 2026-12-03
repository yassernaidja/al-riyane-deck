@echo off
setlocal
title Al-Riyane Deck Studio - Yasser Naidja
cd /d "%~dp0"
if exist "desktop\main.py" (
  del "%TEMP%\al-riyane-unpacked.txt" 2>nul
  goto launch
)
if exist "%TEMP%\al-riyane-unpacked.txt" goto manual
set "DECK_CMD=%~f0"
set "DECK_PS1=%TEMP%\al-riyane-open.ps1"
set "DECK_OUT=%TEMP%\al-riyane-extracted-path.txt"
set "DECK_NEED=desktop\main.py"
set "DECK_LAUNCH=START-STUDIO.cmd"
del "%DECK_OUT%" 2>nul
powershell -NoProfile -ExecutionPolicy Bypass -Command "(Get-Content -LiteralPath $env:DECK_CMD) | Where-Object { $_.StartsWith('::: ') } | ForEach-Object { $_.Substring(4) } | Set-Content -LiteralPath $env:DECK_PS1 -Encoding UTF8; & $env:DECK_PS1; exit $LASTEXITCODE"
if errorlevel 1 goto manual
echo.
echo Studio is starting from the extracted folder:
if exist "%DECK_OUT%" type "%DECK_OUT%"
echo.
echo Open that folder next time, then double-click START-STUDIO.cmd there.
pause
exit /b 0

:launch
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
echo Install Python 3.11 or newer from python.org and include Tcl/Tk.
echo Then double-click START-STUDIO.cmd again.
echo The Studio source has no pip dependencies.
pause
exit /b 1

:manual
echo.
echo Could not open Studio from this copy.
echo.
echo The GitHub download is a zip file. Windows ran this launcher without
echo unpacking the project, so desktop\main.py is not beside it.
echo.
echo 1. Close this window.
echo 2. Open your Downloads folder.
echo 3. Right-click al-riyane-deck-main.zip.
echo 4. Click Extract All, then Extract.
echo 5. Open the extracted folder.
echo 6. Double-click START-STUDIO.cmd in that folder.
echo.
echo Do not double-click the launcher from inside the zip window.
pause
exit /b 1

::: $ErrorActionPreference = 'Stop'
::: try {
:::   $here = $env:DECK_HERE
:::   if (-not $here) { $here = Split-Path -Parent $env:DECK_CMD }
:::   $here = $here.TrimEnd('\')
:::   $cache = Split-Path -Leaf (Split-Path -Parent $here)
:::   $pattern = [char]94 + '[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}_(.+\.zip)\.[0-9A-Za-z]+$'
:::   if ($cache -notmatch $pattern) { exit 2 }
:::   Write-Output 'This launcher was opened from inside the zip. Extracting the full project.'
:::   $zipName = $Matches[1]
:::   $places = @()
:::   try {
:::     $shell = New-Object -ComObject Shell.Application
:::     foreach ($name in @('shell:Downloads','shell:Desktop')) {
:::       $folder = $shell.NameSpace($name)
:::       if ($folder) { $places += $folder.Self.Path }
:::     }
:::   } catch {}
:::   $places += @(
:::     (Join-Path $env:USERPROFILE 'Downloads'),
:::     (Join-Path $env:USERPROFILE 'Desktop'),
:::     (Join-Path $env:USERPROFILE 'Documents'),
:::     (Join-Path $env:USERPROFILE 'OneDrive\Downloads'),
:::     (Join-Path $env:USERPROFILE 'OneDrive\Desktop')
:::   )
:::   $zipPath = $null
:::   foreach ($dir in $places) {
:::     if (-not $dir) { continue }
:::     $candidate = Join-Path $dir $zipName
:::     if (Test-Path -LiteralPath $candidate) { $zipPath = $candidate; break }
:::   }
:::   if (-not $zipPath) {
:::     foreach ($dir in $places) {
:::       if (-not $dir) { continue }
:::       if (-not (Test-Path -LiteralPath $dir)) { continue }
:::       $found = @(Get-ChildItem -LiteralPath $dir -Filter 'al-riyane-deck*.zip' -File -ErrorAction SilentlyContinue)
:::       $best = $null
:::       foreach ($item in $found) {
:::         if (-not $best -or $item.LastWriteTime -gt $best.LastWriteTime) { $best = $item }
:::       }
:::       if ($best) { $zipPath = $best.FullName; break }
:::     }
:::   }
:::   if (-not $zipPath) { exit 2 }
:::   if ($env:DECK_DEST) { $destRoot = $env:DECK_DEST } else { $destRoot = Join-Path $env:USERPROFILE 'Al-Riyane-Deck' }
:::   [void][System.IO.Directory]::CreateDirectory($destRoot)
:::   Add-Type -AssemblyName System.IO.Compression.FileSystem
:::   $archive = [System.IO.Compression.ZipFile]::OpenRead($zipPath)
:::   try {
:::     foreach ($entry in $archive.Entries) {
:::       $relative = $entry.FullName.Replace('\','/')
:::       if ($relative.StartsWith('/') -or $relative.Contains('../')) { continue }
:::       $target = Join-Path $destRoot ($relative.Replace('/','\'))
:::       if ($relative.EndsWith('/')) {
:::         [void][System.IO.Directory]::CreateDirectory($target)
:::         continue
:::       }
:::       $parent = Split-Path -Parent $target
:::       if ($parent) { [void][System.IO.Directory]::CreateDirectory($parent) }
:::       $outStream = [System.IO.File]::Create($target)
:::       try {
:::         $inStream = $entry.Open()
:::         try { $inStream.CopyTo($outStream) } finally { $inStream.Dispose() }
:::       } finally { $outStream.Dispose() }
:::     }
:::   } finally { $archive.Dispose() }
:::   $cmds = @(Get-ChildItem -LiteralPath $destRoot -Filter $env:DECK_LAUNCH -Recurse -File -ErrorAction SilentlyContinue)
:::   $chosen = $null
:::   foreach ($item in $cmds) {
:::     $needed = Join-Path $item.DirectoryName $env:DECK_NEED
:::     if (Test-Path -LiteralPath $needed) { $chosen = $item; break }
:::   }
:::   if (-not $chosen) { exit 3 }
:::   Set-Content -LiteralPath (Join-Path $env:TEMP 'al-riyane-unpacked.txt') -Value $chosen.DirectoryName -Encoding Ascii
:::   if ($env:DECK_OUT) { Set-Content -LiteralPath $env:DECK_OUT -Value $chosen.DirectoryName -Encoding Ascii }
:::   Write-Output ('Extracted ' + $zipPath)
:::   Start-Process -FilePath $chosen.FullName -WorkingDirectory $chosen.DirectoryName
:::   exit 0
::: } catch {
:::   Write-Output $_.Exception.Message
:::   exit 1
::: }

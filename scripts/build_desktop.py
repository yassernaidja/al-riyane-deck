#!/usr/bin/env python3
"""Package a portable Windows x64 app with Python/Tk included. Run on Windows."""
from __future__ import annotations
import os
from pathlib import Path
import shutil
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]

def main():
    if os.name!='nt':
        print('Build the Windows executable on Windows, or use the included windows-latest GitHub job.',file=sys.stderr);return 1
    out=ROOT/'desktop/dist';work=ROOT/'.build/desktop';spec=ROOT/'.build/spec'
    spec.mkdir(parents=True,exist_ok=True)
    version=ROOT/'scripts'/'windows_version.txt'
    args=[sys.executable,'-m','PyInstaller','--clean','--noconfirm','--onedir','--windowed','--noupx','--name','AlRiyaneDeck','--version-file',str(version),'--paths',str(ROOT/'desktop'),'--distpath',str(out),'--workpath',str(work),'--specpath',str(spec),'--icon',str(ROOT/'desktop/assets/app.ico'),'--add-data',str(ROOT/'desktop/assets')+os.pathsep+'assets','--add-data',str(ROOT/'desktop/deck/icon_data.json')+os.pathsep+'deck',str(ROOT/'desktop/main.py')]
    subprocess.run(args,cwd=ROOT,check=True)
    package=out/'AlRiyaneDeck'
    for file in ['LICENSE','THIRD_PARTY_NOTICES.md','docs/DESKTOP.md']:
        shutil.copy2(ROOT/file,package/Path(file).name)
    # Retain interpreter and Tcl/Tk notices alongside the original project license.
    notices=package/'runtime-licenses';notices.mkdir(exist_ok=True)
    for candidate in [Path(sys.base_prefix)/'LICENSE.txt',Path(sys.base_prefix)/'LICENSE',Path(sys.base_prefix)/'tcl/tcl8.6/license.terms',Path(sys.base_prefix)/'tcl/tk8.6/license.terms']:
        if candidate.is_file():shutil.copy2(candidate,notices/(candidate.parent.name+'-'+candidate.name))
    dist=ROOT/'dist';dist.mkdir(exist_ok=True)
    archive=shutil.make_archive(str(dist/'Al-Riyane-Deck-Windows'),'zip',root_dir=out,base_dir='AlRiyaneDeck')
    print('Portable Windows app:',archive)
    return 0
if __name__=='__main__':raise SystemExit(main())

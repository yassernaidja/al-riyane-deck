#!/usr/bin/env python3
"""Offline checks: syntax, unit tests, portable C++ logic, and JS tests."""
from pathlib import Path
import shutil
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
def run(args):
    print('+',' '.join(map(str,args)),flush=True);subprocess.run(list(map(str,args)),cwd=ROOT,check=True)
def main():
    run([sys.executable,'-m','compileall','-q','desktop','scripts'])
    run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_*.py','-v'])
    if shutil.which('g++'):
        out=ROOT/'.build';out.mkdir(exist_ok=True);binary=out/('firmware-math.exe' if sys.platform=='win32' else 'firmware-math')
        run(['g++','-std=c++11','-Wall','-Wextra','-Werror','tests/firmware_math.cpp','-o',binary]);run([binary])
    else:print('SKIP: C++ math checks require g++.')
    if shutil.which('node'):
        for script in ('web/app.js','web/state.js','web/site-config.js'):
            run(['node','--check',script])
        run(['node','--test','tests/web.test.mjs'])
    else:print('SKIP: browser helper tests require Node.js.')
if __name__=='__main__':main()

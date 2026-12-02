#!/usr/bin/env python3
"""Build the actual firmware and complete web installer in an isolated venv.

Needs Python 3.11+ and internet for first-time downloads. Never flashes a device.
Use --serve to open the finished local installer and --desktop on Windows to
also package the native application. The process stops on the first failure.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parents[1]


def run(command, log):
    """Stream child output, including carriage-return progress from PlatformIO.

    PlatformIO prints toolchain downloads as ``Downloading 0%\\r``. A line-based
    reader never flushes those updates, so BUILD-FIRMWARE.cmd looks frozen.
    """
    command = list(map(str, command))
    heading = '+ ' + ' '.join(command)
    print(heading, flush=True)
    log.write(heading + '\n')
    log.flush()
    with subprocess.Popen(
        command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding='utf-8', errors='replace', bufsize=1,
    ) as process:
        pending = ''
        while True:
            chunk = process.stdout.read(256)
            if not chunk:
                break
            pending += chunk
            while True:
                cut = len(pending)
                for index, char in enumerate(pending):
                    if char in '\r\n':
                        cut = index
                        break
                else:
                    break
                line = pending[:cut].rstrip()
                pending = pending[cut + 1:]
                if not line:
                    continue
                print(line, flush=True)
                log.write(line + '\n')
                log.flush()
        if pending.strip():
            print(pending.rstrip(), flush=True)
            log.write(pending.rstrip() + '\n')
        log.flush()
        result = process.wait()
    if result:
        raise subprocess.CalledProcessError(result, command)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', default='', help='Optional owner/repository for links on custom domains.')
    parser.add_argument('--serve', action='store_true', help='Open the local installer after successful packaging.')
    parser.add_argument('--desktop', action='store_true', help='Also build the portable Windows executable; Windows only.')
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        parser.error('Python 3.11 or newer is required. Python 3.12 is used by CI.')
    if sys.version_info >= (3, 14):
        print(
            f'Python {sys.version_info.major}.{sys.version_info.minor} is newer than the CI pin (3.12). '
            'The isolated build environment still uses it. If PlatformIO fails to compile, install Python 3.12 and run this again.',
            flush=True,
        )
    if args.desktop and os.name != 'nt':
        parser.error('The Windows executable must be packaged on Windows. Omit --desktop to build firmware and website here.')
    work = ROOT / '.build'
    work.mkdir(exist_ok=True)
    environment = work / 'tools'
    python = environment / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    logfile = work / 'prepare-installer.log'
    try:
        with logfile.open('w', encoding='utf-8') as log:
            if not python.is_file():
                print('Creating an isolated build environment…', flush=True)
                venv.EnvBuilder(with_pip=True).create(environment)
            packages = ['platformio==6.1.18', 'esptool==4.8.1']
            if args.desktop:
                packages.append('pyinstaller==6.12.0')
            run([python, '-m', 'pip', 'install', '--disable-pip-version-check', *packages], log)
            run([python, 'scripts/build_firmware.py'], log)
            run([python, 'scripts/vendor_flasher.py'], log)
            run([python, 'scripts/package_web.py', '--repository', args.repository], log)
            if args.desktop:
                run([python, 'scripts/build_desktop.py'], log)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f'\nBuild stopped: {exc}\nLog: {logfile}\nNo successful completion is being reported. Fix the error and run this command again.', file=sys.stderr)
        return 1
    print('\nReady: dist/Al-Riyane-Deck-Web-Server.zip')
    print('It includes the compiled firmware, manifests, hashes and local browser installer scripts.')
    print('Upload all ZIP contents to your HTTPS server, or use the local installer.')
    if args.serve:
        try:
            return subprocess.call([str(python), 'scripts/serve_web.py', '--open'], cwd=ROOT)
        except KeyboardInterrupt:
            return 0
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

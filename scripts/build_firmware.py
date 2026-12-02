#!/usr/bin/env python3
"""Compile the CYD firmware and publish merged, checksummed web images.

No placeholder binaries are generated. An unsuccessful build leaves the last
successful firmware directory untouched. --skip-compile requires matching
source stamps from a previous successful compilation.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
VARIANTS = ('cyd-ili9341', 'cyd-ili9341-inverted', 'cyd-st7789')
PRODUCT = 'al-riyane-deck'
# Pinned by espressif32@6.10.0. PlatformIO follows a redirect to this GitHub
# release and can sit at 0 bytes. curl resumes the same file reliably.
FRAMEWORK = {
    'name': 'framework-arduinoespressif32',
    'version': '3.20017.241212+sha.dcc1105b',
    'sha256': '7dbcfb86f9dfd5ecf6c881ed8226239d9ef63f27e1e1a2ddd87a87762e2ffbc9',
    'url': 'https://github.com/ivankravets/pioreg-ci-mirror/releases/download/framework-arduinoespressif32/7d2765c-framework-arduinoespressif32-3.20017.241212+sha.dcc1105b.tar.gz',
    'id': 8070,
}


def run(args, cwd=ROOT):
    command = list(map(str, args))
    print('+', ' '.join(command), flush=True)
    subprocess.run(command, cwd=cwd, check=True)


def ensure_arduino_framework():
    """Install the pinned Arduino-ESP32 package if PlatformIO does not have it.

    A missing package is downloaded with curl, checked against the registry
    SHA-256, and unpacked into the PlatformIO package directory. Compilation
    then skips the downloader that stalls on this host.
    """
    packages = Path(os.environ.get('PLATFORMIO_CORE_DIR', Path.home() / '.platformio')) / 'packages'
    destination = packages / FRAMEWORK['name']
    marker = destination / '.piopm'
    if marker.is_file() and (destination / 'cores').is_dir():
        try:
            installed = json.loads(marker.read_text(encoding='utf-8'))
        except json.JSONDecodeError:
            installed = {}
        if installed.get('version') == FRAMEWORK['version']:
            return
    archive = ROOT / '.build' / 'dl' / f"{FRAMEWORK['name']}.tar.gz"
    archive.parent.mkdir(parents=True, exist_ok=True)
    if not archive.is_file() or hashlib.sha256(archive.read_bytes()).hexdigest() != FRAMEWORK['sha256']:
        curl = shutil.which('curl') or shutil.which('curl.exe')
        if not curl:
            print('curl is not available. PlatformIO will download the Arduino framework itself.', flush=True)
            return
        print('Downloading the Arduino-ESP32 framework (about 235 MB). This can take several minutes.', flush=True)
        run([curl, '-L', '--fail', '--retry', '5', '--retry-all-errors', '--retry-delay', '2', '-C', '-', '-o', archive, FRAMEWORK['url']])
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest != FRAMEWORK['sha256']:
        raise ValueError(f'Arduino framework checksum mismatch: {digest}')
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    with tarfile.open(archive, 'r:gz') as bundle:
        if sys.version_info >= (3, 12):
            bundle.extractall(destination, filter='data')
        else:
            bundle.extractall(destination)
    children = [path for path in destination.iterdir() if path.name != '.piopm']
    if len(children) == 1 and children[0].is_dir() and (children[0] / 'cores').is_dir():
        inner = children[0]
        for path in inner.iterdir():
            path.rename(destination / path.name)
        inner.rmdir()
    marker.write_text(json.dumps({
        'type': 'framework',
        'name': FRAMEWORK['name'],
        'version': FRAMEWORK['version'],
        'spec': {'owner': 'platformio', 'id': FRAMEWORK['id'], 'name': FRAMEWORK['name'], 'requirements': '~3.20017.0', 'uri': None},
    }, indent=2) + '\n', encoding='utf-8')
    print(f'Installed {FRAMEWORK["name"]} {FRAMEWORK["version"]}', flush=True)


def project_dir():
    """Return a project path the ESP32 toolchain can compile.

    The xtensa tools and generated build scripts break when the project path
    contains spaces. This checkout lives under ``3D and Electronics``, so on
    Windows the compile runs through a temporary directory junction.
    """
    if os.name != 'nt' or ' ' not in str(ROOT):
        return ROOT, None
    link = Path(tempfile.gettempdir()) / 'al-riyane-deck-src'
    if link.exists():
        # Recreate only our junction. Never delete a real directory.
        subprocess.run(['cmd', '/c', 'rmdir', str(link)], check=False, capture_output=True)
        if link.exists() and not link.is_symlink() and any(link.iterdir()):
            raise OSError(f'{link} exists and is not an empty junction. Remove it and build again.')
        if link.exists():
            link.unlink()
    subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(ROOT)], check=True)
    return link, link


def source_fingerprint(root=ROOT):
    """Bind the distribution to its firmware sources and asset header."""
    paths = [root / 'VERSION', root / 'firmware/platformio.ini']
    for directory in ('firmware/src', 'firmware/include', 'firmware/lib'):
        folder = root / directory
        if folder.is_dir():
            paths.extend(p for p in folder.rglob('*') if p.is_file())
    digest = hashlib.sha256()
    for path in sorted(paths):
        relative = path.relative_to(root).as_posix().encode('utf-8')
        content = path.read_bytes()
        digest.update(relative + b'\0' + str(len(content)).encode() + b'\0' + content)
    return digest.hexdigest()


def inspect_image(path):
    """Basic distribution sanity check; not hardware validation or signing."""
    data = Path(path).read_bytes()
    if not 65536 < len(data) <= 4 * 1024 * 1024 or data[4096] != 0xE9 or data[65536] != 0xE9:
        raise ValueError(f'{path}: expected a merged ESP32 image with bootloader at 0x1000 and application at 0x10000.')
    return {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}


def build(variants, skip_compile=False):
    version = (ROOT / 'VERSION').read_text().strip()
    if not re.fullmatch(r'\d+\.\d+\.\d+', version):
        raise ValueError('VERSION must contain a three-part version number.')
    if any(v not in VARIANTS for v in variants):
        raise ValueError('Unsupported firmware variant.')
    fingerprint = source_fingerprint()
    if not skip_compile:
        ensure_arduino_framework()
        compile_root, junction = project_dir()
        try:
            if junction:
                print(f'Project path contains spaces. Compiling through {compile_root}', flush=True)
            command = [sys.executable, '-m', 'platformio', 'run', '-d', compile_root / 'firmware']
            for variant in variants:
                command += ['-e', variant]
            run(command)
            for variant in variants:
                (ROOT / 'firmware/.pio/build' / variant / 'al-riyane-source.sha256').write_text(fingerprint + '\n')
        finally:
            if junction and junction.exists():
                subprocess.run(['cmd', '/c', 'rmdir', str(junction)], check=False, capture_output=True)
    else:
        for variant in variants:
            stamp = ROOT / 'firmware/.pio/build' / variant / 'al-riyane-source.sha256'
            if not stamp.is_file() or stamp.read_text().strip() != fingerprint:
                raise ValueError(f'{variant}: cached firmware does not match these sources. Compile without --skip-compile.')

    core = Path(os.environ.get('PLATFORMIO_CORE_DIR', Path.home() / '.platformio'))
    candidates = list((core / 'packages').glob('framework-arduinoespressif32*/tools/partitions/boot_app0.bin'))
    if not candidates:
        raise FileNotFoundError('Arduino boot_app0.bin not found in the PlatformIO package directory.')
    destination = ROOT / 'web/firmware'
    workspace = ROOT / '.build'
    workspace.mkdir(exist_ok=True)
    info = {
        'product': PRODUCT,
        'ready': True,
        'version': version,
        'source_sha256': fingerprint,
        'variants': [],
        'built_at': datetime.now(timezone.utc).isoformat(),
        'commit': os.environ.get('GITHUB_SHA', 'local-build'),
        'hardware_tested': False,
    }
    with tempfile.TemporaryDirectory(prefix='firmware-', dir=workspace) as temporary:
        staging = Path(temporary)
        if (destination / 'README.md').is_file():
            shutil.copy2(destination / 'README.md', staging / 'README.md')
        checksums = []
        for variant in variants:
            built = ROOT / 'firmware/.pio/build' / variant
            inputs = [built / 'bootloader.bin', built / 'partitions.bin', candidates[0], built / 'firmware.bin']
            for path in inputs:
                if not path.is_file():
                    raise FileNotFoundError(f'Missing compiler output: {path}')
            run([sys.executable, '-m', 'esptool', '--chip', 'esp32', 'image_info', inputs[3]])
            image_name = f'al-riyane-deck-{variant}.bin'
            output = staging / image_name
            run([
                sys.executable, '-m', 'esptool', '--chip', 'esp32', 'merge_bin',
                '-o', output, '--flash_mode', 'dio', '--flash_freq', '40m', '--flash_size', '4MB',
                '0x1000', inputs[0], '0x8000', inputs[1], '0xe000', inputs[2], '0x10000', inputs[3],
            ])
            metadata = inspect_image(output)
            manifest_name = f'manifest-{variant}.json'
            manifest = {
                'name': 'Al-Riyane Deck',
                'version': version,
                'new_install_prompt_erase': True,
                'new_install_improv_wait_time': 0,
                'builds': [{'chipFamily': 'ESP32', 'parts': [{'path': image_name, 'offset': 0}]}],
            }
            (staging / manifest_name).write_text(json.dumps(manifest, indent=2) + '\n')
            info['variants'].append({'id': variant, 'manifest': manifest_name, 'image': image_name, **metadata})
            checksums.append(f'{metadata["sha256"]}  {image_name}')
        (staging / 'SHA256SUMS.txt').write_text('\n'.join(checksums) + '\n')
        (staging / 'build-info.json').write_text(json.dumps(info, indent=2) + '\n')
        backup = destination.with_name('firmware.previous')
        if backup.exists():
            shutil.rmtree(backup)
        moved = False
        try:
            if destination.exists():
                destination.rename(backup)
                moved = True
            staging.rename(destination)
        except OSError:
            if moved and not destination.exists():
                backup.rename(destination)
            raise
        if backup.exists():
            shutil.rmtree(backup)
    print(f'Compiled and merged {len(variants)} firmware images into {destination}')
    print('Compilation is not a physical-board test. Follow docs/HARDWARE.md before release.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--variant', choices=VARIANTS, action='append')
    parser.add_argument('--skip-compile', action='store_true', help='Merge only outputs whose source stamps match.')
    args = parser.parse_args()
    try:
        build(args.variant or VARIANTS, args.skip_compile)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f'Firmware build failed: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

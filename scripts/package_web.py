#!/usr/bin/env python3
"""Package the complete static installer; reject missing or stale firmware."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
from build_firmware import inspect_image, source_fingerprint, VARIANTS
from package_studio_source import package as package_studio
from vendor_flasher import VERSION as FLASHER_VERSION

ROOT = Path(__file__).resolve().parents[1]


def verify_distribution(root=ROOT):
    info = json.loads((root / 'web/firmware/build-info.json').read_text())
    if info.get('product') != 'al-riyane-deck' or info.get('ready') is not True or not info.get('variants'):
        raise ValueError('No compiled firmware is present. Run BUILD-FIRMWARE.cmd or the GitHub build workflow first.')
    if info.get('source_sha256') != source_fingerprint(root):
        raise ValueError('The firmware does not match these sources. Rebuild before publishing.')
    if info.get('version') != (root / 'VERSION').read_text().strip():
        raise ValueError('The firmware release version is stale.')
    if {v['id'] for v in info['variants']} != set(VARIANTS):
        raise ValueError('Build all controller variants before packaging the website.')
    for item in info['variants']:
        if not re.fullmatch(r'[a-z0-9.-]+\.bin', item['image']) or not re.fullmatch(r'[a-z0-9-]+\.json', item['manifest']):
            raise ValueError('Invalid firmware filename.')
        actual = inspect_image(root / 'web/firmware' / item['image'])
        if actual != {key: item[key] for key in ('sha256', 'bytes')}:
            raise ValueError('Firmware integrity check failed.')
        manifest = json.loads((root / 'web/firmware' / item['manifest']).read_text())
        expected = [{'chipFamily': 'ESP32', 'parts': [{'path': item['image'], 'offset': 0}]}]
        if manifest.get('builds') != expected or manifest.get('name') != 'Al-Riyane Deck' or manifest.get('version') != info['version']:
            raise ValueError('Manifest and merged image do not match.')
    vendor = root / 'web/vendor/esp-web-tools'
    metadata = json.loads((vendor / 'vendor-info.json').read_text())
    if metadata.get('ready') is not True or metadata.get('version') != FLASHER_VERSION or not (vendor / 'install-button.js').is_file():
        raise ValueError('Bundle ESP Web Tools before packaging: python scripts/vendor_flasher.py')
    for name, expected in metadata['files'].items():
        path = (vendor / name).resolve()
        if not path.is_relative_to(vendor.resolve()) or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError('Bundled installer script integrity check failed.')
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', default='')
    args = parser.parse_args()
    if args.repository and not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*/[A-Za-z0-9_-][A-Za-z0-9_.-]*', args.repository):
        parser.error('Repository must be owner/name.')
    try:
        verify_distribution()
        package_studio()
        settings = {'repository': args.repository, 'espWebToolsVersion': FLASHER_VERSION, 'localFlasher': True}
        (ROOT / 'web/site-config.js').write_text('window.AL_RIYANE_SITE = ' + json.dumps(settings, indent=2) + ';\n')
        for name in ('LICENSE', 'THIRD_PARTY_NOTICES.md'):
            shutil.copy2(ROOT / name, ROOT / 'web' / name)
        (ROOT / 'dist').mkdir(exist_ok=True)
        output = shutil.make_archive(str(ROOT / 'dist/Al-Riyane-Deck-Web-Server'), 'zip', root_dir=ROOT / 'web')
        print('Built website including firmware, browser installer and Studio source:', output)
        print('Upload all archive contents to your HTTPS server. Do not upload source in its place.')
    except (OSError, ValueError, KeyError) as exc:
        raise SystemExit(f'Website packaging refused: {exc}')


if __name__ == '__main__':
    main()

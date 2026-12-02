#!/usr/bin/env python3
"""Fetch the pinned ESP Web Tools distribution for same-origin static hosting.

Uses npm registry SHA-512 integrity metadata, refuses traversal/symlink members,
and copies the package license. No Node installation is required.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import shutil
import tarfile
import tempfile
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
VERSION = '10.5.2'
MAX_DOWNLOAD = 32 * 1024 * 1024


def download(url):
    if urlparse(url).scheme != 'https' or urlparse(url).hostname != 'registry.npmjs.org':
        raise ValueError('Only the official HTTPS npm registry is accepted.')
    request = Request(url, headers={'User-Agent': 'Al-Riyane-Deck-build/1.1.0'})
    with urlopen(request, timeout=90) as response:
        data = response.read(MAX_DOWNLOAD + 1)
    if len(data) > MAX_DOWNLOAD:
        raise ValueError('Package download exceeded 32 MiB.')
    return data


def check_integrity(data, integrity):
    if not isinstance(integrity, str) or not integrity.startswith('sha512-'):
        raise ValueError('The registry did not provide a SHA-512 integrity value.')
    expected = base64.b64decode(integrity[7:], validate=True)
    if hashlib.sha512(data).digest() != expected:
        raise ValueError('The downloaded ESP Web Tools package failed its integrity check.')


def extract_distribution(data, destination):
    """Extract only regular web-distribution/license files; never tar.extractall."""
    count = 0
    written = 0
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            if path.is_absolute() or '..' in path.parts or member.issym() or member.islnk():
                raise ValueError('Unsafe path or link in the package archive.')
            if not member.isfile():
                continue
            parts = path.parts
            if parts[:3] == ('package', 'dist', 'web'):
                relative = Path(*parts[3:])
            elif parts[:1] == ('package',) and len(parts) == 2 and parts[1].lower().startswith(('license', 'notice')):
                relative = Path(parts[1])
            else:
                continue
            if not relative.parts or member.size > MAX_DOWNLOAD:
                raise ValueError('Invalid distribution member.')
            stream = archive.extractfile(member)
            if stream is None:
                raise ValueError('Unreadable package member.')
            payload = stream.read(MAX_DOWNLOAD + 1)
            written += len(payload)
            if len(payload) != member.size or written > 64 * 1024 * 1024:
                raise ValueError('Distribution extraction size limit exceeded.')
            output = destination / relative
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(payload)
            count += 1
    if not (destination / 'install-button.js').is_file():
        raise ValueError('Pinned package has no dist/web/install-button.js.')
    if not any(p.name.lower().startswith('license') for p in destination.iterdir()):
        raise ValueError('The package license was not found; refusing to redistribute without it.')
    return count


def vendor():
    metadata = json.loads(download(f'https://registry.npmjs.org/esp-web-tools/{VERSION}'))
    if metadata.get('name') != 'esp-web-tools' or metadata.get('version') != VERSION:
        raise ValueError('Unexpected npm package identity.')
    distribution = metadata['dist']
    data = download(distribution['tarball'])
    check_integrity(data, distribution['integrity'])
    parent = ROOT / 'web/vendor'
    parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='esp-web-tools-', dir=parent) as temporary:
        staging = Path(temporary)
        count = extract_distribution(data, staging)
        files = {p.relative_to(staging).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(staging.rglob('*')) if p.is_file()}
        info = {'ready': True, 'package': 'esp-web-tools', 'version': VERSION, 'registry_integrity': distribution['integrity'], 'archive_sha256': hashlib.sha256(data).hexdigest(), 'files': files}
        (staging / 'vendor-info.json').write_text(json.dumps(info, indent=2) + '\n')
        destination = parent / 'esp-web-tools'
        if destination.exists():
            shutil.rmtree(destination)
        staging.rename(destination)
    print(f'Bundled ESP Web Tools {VERSION}: {count} distribution/license files.')


if __name__ == '__main__':
    try:
        vendor()
    except Exception as exc:
        raise SystemExit(f'Installer bundling failed: {exc}')

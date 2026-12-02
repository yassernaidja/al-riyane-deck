#!/usr/bin/env python3
"""Create a runnable Studio source download. This is not a Windows executable."""
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def package():
    destination = ROOT / 'web/downloads/Al-Riyane-Deck-Studio-Source.zip'
    destination.parent.mkdir(parents=True, exist_ok=True)
    selected = [ROOT / name for name in ('START-STUDIO.cmd', 'start-studio.sh', 'LICENSE', 'THIRD_PARTY_NOTICES.md', 'VERSION', 'docs/DESKTOP.md', 'docs/SOURCES.md')]
    selected.extend(p for p in (ROOT / 'desktop').rglob('*') if p.is_file() and '__pycache__' not in p.parts and 'dist' not in p.relative_to(ROOT / 'desktop').parts and p.suffix not in ('.pyc', '.pyo'))
    readme = '''Al-Riyane Deck Studio\n\nThis download contains the complete desktop application SOURCE, not an .exe.\n\nWindows: install Python 3.11+ with Tcl/Tk, then double-click START-STUDIO.cmd.\nNo pip packages are required for the editor or native serial action engine.\n\nConnect the flashed board, review the actions, Save & sync, then Arm.\nKeep Studio open while using the deck. STOP / Ctrl+Alt+F12 cancels queued actions.\nThe computer action engine is Windows-only. Linux/macOS can preview the editor.\n\nRead docs/DESKTOP.md for configuration details.\n'''
    with zipfile.ZipFile(destination, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        archive.writestr('Al-Riyane-Deck-Studio/START-HERE.txt', readme)
        for path in sorted(selected):
            archive.write(path, 'Al-Riyane-Deck-Studio/' + path.relative_to(ROOT).as_posix())
    print('Studio source download:', destination)
    return destination


if __name__ == '__main__':
    package()

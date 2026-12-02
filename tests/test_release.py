"""Offline build-contract checks. No test fixture is deployable firmware."""
from pathlib import Path
import base64
import hashlib
import io
import json
import re
import sys
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from build_firmware import source_fingerprint, VARIANTS
from vendor_flasher import check_integrity, extract_distribution
from package_web import verify_distribution


class ReleaseTests(unittest.TestCase):
    def test_version_agrees_across_components(self):
        version=(ROOT/'VERSION').read_text().strip()
        self.assertIn(f'__version__ = "{version}"', (ROOT/'desktop/deck/__init__.py').read_text())
        self.assertIn(f'constexpr char VERSION[]="{version}"', (ROOT/'firmware/src/main.cpp').read_text())
        self.assertEqual(json.loads((ROOT/'web/package.json').read_text())['version'], version)

    def test_each_display_variant_has_a_real_platformio_environment(self):
        ini=(ROOT/'firmware/platformio.ini').read_text()
        for variant in VARIANTS:
            self.assertIn(f'[env:{variant}]',ini)
        st7789=ini.split('[env:cyd-st7789]',1)[1]
        self.assertIn('ST7789_DRIVER',st7789)
        self.assertNotIn('ILI9341_DRIVER',st7789)

    def test_brand_and_protocol_match(self):
        self.assertEqual(json.loads((ROOT/'brand.json').read_text())['name'], 'Al-Riyane Deck')
        self.assertIn('d["product"]="al-riyane-deck"', (ROOT/'firmware/src/main.cpp').read_text())
        self.assertIn("!='al-riyane-deck'", (ROOT/'desktop/deck/serial_io.py').read_text())

    def test_source_fingerprint_is_stable_and_tracks_changes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/'firmware/src').mkdir(parents=True)
            (root/'firmware/include').mkdir()
            (root/'VERSION').write_text('1.1.0')
            (root/'firmware/platformio.ini').write_text('[env:test]')
            source=root/'firmware/src/main.cpp'
            source.write_text('int test;')
            first=source_fingerprint(root)
            self.assertEqual(first,source_fingerprint(root))
            source.write_text('int changed;')
            self.assertNotEqual(first,source_fingerprint(root))

    def test_unbuilt_source_cannot_be_packaged_as_flash_ready(self):
        info=json.loads((ROOT/'web/firmware/build-info.json').read_text())
        if not info['ready']:
            with self.assertRaisesRegex(ValueError,'No compiled firmware'):
                verify_distribution()

    def test_matching_package_integrity(self):
        data=b'unit-test fixture; not vendor code'
        integrity='sha512-'+base64.b64encode(hashlib.sha512(data).digest()).decode()
        check_integrity(data,integrity)
        with self.assertRaises(ValueError):
            check_integrity(data+b'tampered',integrity)

    def test_weak_integrity_value_is_rejected(self):
        with self.assertRaises(ValueError):
            check_integrity(b'fixture','sha1-deadbeef')

    @staticmethod
    def archive(files,symlink=None):
        data=io.BytesIO()
        with tarfile.open(fileobj=data,mode='w:gz') as tar:
            for name,payload in files.items():
                member=tarfile.TarInfo(name);member.size=len(payload)
                tar.addfile(member,io.BytesIO(payload))
            if symlink:
                member=tarfile.TarInfo(symlink);member.type=tarfile.SYMTYPE;member.linkname='/tmp/outside'
                tar.addfile(member)
        return data.getvalue()

    def test_distribution_extraction_limits_files(self):
        fixture=self.archive({'package/dist/web/install-button.js':b'// unit-test fixture, never shipped', 'package/LICENSE':b'test fixture license', 'package/src/unused.ts':b'ignore'})
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            self.assertEqual(extract_distribution(fixture,root),2)
            self.assertTrue((root/'install-button.js').is_file())
            self.assertFalse((root/'unused.ts').exists())

    def test_distribution_rejects_traversal(self):
        fixture=self.archive({'package/dist/web/../../escape.js':b'bad'})
        with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
            extract_distribution(fixture,Path(d))

    def test_distribution_rejects_links(self):
        fixture=self.archive({},symlink='package/dist/web/link.js')
        with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
            extract_distribution(fixture,Path(d))

    def test_distribution_requires_license(self):
        fixture=self.archive({'package/dist/web/install-button.js':b'// test fixture'})
        with tempfile.TemporaryDirectory() as d, self.assertRaisesRegex(ValueError,'license'):
            extract_distribution(fixture,Path(d))

    def test_source_site_does_not_render_duplicate_unsupported_slots(self):
        html=(ROOT/'web/index.html').read_text()
        self.assertNotIn('slot="unsupported"',html)
        self.assertNotIn('slot="not-allowed"',html)
        self.assertIn('id="build-help"',html)


if __name__=='__main__':
    unittest.main()

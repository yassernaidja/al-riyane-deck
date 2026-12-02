from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from build_firmware import inspect_image

class BuildTests(unittest.TestCase):
    def test_invalid_image_never_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'invalid.bin';p.write_bytes(b'NOT FIRMWARE')
            with self.assertRaises(ValueError):inspect_image(p)
    def test_missing_image_fails(self):
        with self.assertRaises(FileNotFoundError):inspect_image(Path('/not/a/real/firmware.bin'))
    def test_source_kit_has_no_fake_binaries(self):
        root=Path(__file__).resolve().parents[1]
        import json
        info=json.loads((root/'web/firmware/build-info.json').read_text())
        if not info['ready']:self.assertEqual(list((root/'web/firmware').glob('*.bin')),[])

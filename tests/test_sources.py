import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import sources
import verify

class SourceSafetyTests(unittest.TestCase):
    def test_feed_cannot_float(self):
        for data in [b'src-git luci https://example.com/luci.git;main',
                     b'src-git luci https://example.com/luci.git',
                     b'src-link luci /tmp/luci']:
            with self.assertRaises(ValueError):
                sources.parse_feeds(data)

    def test_lock_rejects_missing_patch_and_floating_commit(self):
        lock = sources.load(ROOT / 'sources.lock.json')
        for kind in ['missing', 'floating']:
            bad = copy.deepcopy(lock)
            if kind == 'missing':
                bad['patches'].pop(next(iter(bad['patches'])))
            else:
                bad['sonic']['commit'] = 'master'
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / 'lock.json'
                path.write_text(json.dumps(bad))
                with self.assertRaises(ValueError):
                    sources.load(path)

    def test_defconfig_cannot_drop_firewall(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / '.config'
            path.write_text('\n'.join(f'CONFIG_{k}=y' for k in verify.REQUIRED if k != 'PACKAGE_firewall4'))
            with self.assertRaisesRegex(ValueError, 'PACKAGE_firewall4'):
                verify.config(path)

if __name__ == '__main__':
    unittest.main()

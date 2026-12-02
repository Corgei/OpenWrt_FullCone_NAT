import gzip
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

@unittest.skipIf(os.name == 'nt', 'Runs in Linux validation CI')
class ImporterSafetyTests(unittest.TestCase):
    def invoke(self, payload, expected=None, execute=False):
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            image = temp / 'openwrt-test-x86-64-generic-ext4-combined.img.gz'
            image.write_bytes(payload)
            sentinel = temp / 'host-command-called'
            for name in ['qm', 'pvesh', 'pvesm']:
                fake = temp / name
                fake.write_text(f'#!/bin/sh\ntouch "{sentinel}"\nexit 1\n')
                fake.chmod(0o755)
            env = dict(os.environ, PATH=str(temp) + os.pathsep + os.environ['PATH'])
            command = ['bash', str(ROOT / 'scripts/proxmox-import.sh')]
            if execute:
                command.append('--execute')
            command += ['900', 'local-lvm', str(image), expected or hashlib.sha256(payload).hexdigest()]
            result = subprocess.run(command, env=env, capture_output=True, text=True)
            self.assertFalse(sentinel.exists(), result.stdout + result.stderr)
            return result

    def test_preview_never_calls_proxmox(self):
        result = self.invoke(gzip.compress(b'test disk image'))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Preview only', result.stdout)

    def test_bad_hash_blocks_even_explicit_execution(self):
        result = self.invoke(gzip.compress(b'test disk image'), expected='0' * 64, execute=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Checksum mismatch', result.stderr)

    def test_corrupt_gzip_blocks_explicit_execution(self):
        result = self.invoke(b'not a compressed image', execute=True)
        self.assertNotEqual(result.returncode, 0)

if __name__ == '__main__':
    unittest.main()

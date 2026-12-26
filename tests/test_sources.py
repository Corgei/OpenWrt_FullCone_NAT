import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import sources
import verify
import release_version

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

    def test_build_name_uses_resolved_version_and_internal_version(self):
        lock = sources.load(ROOT / 'sources.lock.json')
        lock['openwrt']['version'] = '25.12.7'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'config').mkdir()
            version = root / 'config/release-version'
            version.write_text('v1.2\n')
            with mock.patch.object(sources, 'ROOT', root):
                self.assertEqual(sources.build_name(lock), 'openwrt-25.12.7-v1.2')
                version.write_text('../bad')
                with self.assertRaisesRegex(ValueError, 'Internal release version'):
                    sources.build_name(lock)

    def test_build_name_uses_workflow_version(self):
        lock = sources.load(ROOT / 'sources.lock.json')
        with mock.patch.dict('os.environ', {'RELEASE_VERSION': 'v1.8'}):
            self.assertEqual(sources.build_name(lock), 'openwrt-25.12.6-v1.8')
        with mock.patch.dict('os.environ', {'RELEASE_VERSION': ''}):
            with self.assertRaisesRegex(ValueError, 'Internal release version'):
                sources.build_name(lock)

    def test_release_version_advances_per_openwrt_version_across_pages(self):
        lock = sources.load(ROOT / 'sources.lock.json')
        pages = [
            [{'tag_name': 'owrt-25.12.6-first', 'name': 'openwrt-25.12.6-v1.9'},
             {'tag_name': 'owrt-25.12.7-first', 'name': 'openwrt-25.12.7-v1.50'}],
            [{'tag_name': 'owrt-25.12.6-second', 'name': 'openwrt-25.12.6-v1.10'}],
        ]
        self.assertEqual(release_version.resolve(lock, 'owrt-25.12.6-new', pages),
                         {'exists': False, 'version': 'v1.11'})
        self.assertEqual(release_version.resolve(lock, 'owrt-25.12.6-first', pages),
                         {'exists': True, 'version': 'v1.9'})
        lock['openwrt']['version'] = '25.12.8'
        self.assertEqual(release_version.resolve(lock, 'owrt-25.12.8-new', pages),
                         {'exists': False, 'version': 'v1.0'})

    def test_release_version_rejects_ambiguous_or_invalid_history(self):
        lock = sources.load(ROOT / 'sources.lock.json')
        releases = [{'tag_name': 'owrt-25.12.6-first', 'name': 'openwrt-25.12.6-v1.0'},
                    {'tag_name': 'owrt-25.12.6-second', 'name': 'openwrt-25.12.6-v1.0'}]
        with self.assertRaisesRegex(ValueError, 'Duplicate internal version'):
            release_version.resolve(lock, 'owrt-25.12.6-new', [releases])
        releases[1]['name'] = 'unrecognized'
        with self.assertRaisesRegex(ValueError, 'Cannot determine'):
            release_version.resolve(lock, 'owrt-25.12.6-new', [releases])
        with self.assertRaisesRegex(ValueError, 'paginated GitHub releases'):
            release_version.resolve(lock, 'owrt-25.12.6-new', {'message': 'failed'})

    def test_copy_images_keeps_compatible_and_versioned_names(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            out, dist = root / 'out', root / 'dist'
            out.mkdir()
            dist.mkdir()
            suffixes = ['generic-ext4-combined.img.gz', 'generic-ext4-combined-efi.img.gz']
            for suffix in suffixes:
                with (out / f'openwrt-x86-64-{suffix}').open('wb') as image:
                    image.write(b'firmware')
                    image.truncate(5_000_000)
            name = 'openwrt-25.12.6-v1.0'
            verify.copy_images(out, dist, name)
            for suffix in suffixes:
                original = dist / f'openwrt-x86-64-{suffix}'
                versioned = dist / f'{name}-x86-64-{suffix}'
                self.assertEqual(sources.sha(original.read_bytes()), sources.sha(versioned.read_bytes()))

    def test_copy_images_rejects_missing_image(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(ValueError, 'Missing/invalid image'):
                verify.copy_images(root, root, 'openwrt-25.12.6-v1.0')

    def test_artifacts_record_names_and_checksums(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tree = root / 'work/openwrt'
            out = tree / 'bin/targets/x86/64'
            out.mkdir(parents=True)
            (root / 'config').mkdir()
            (root / 'config/release-version').write_text('v1.0\n')
            (root / 'config/ow-vm-packages.txt').write_text('')
            (tree / '.config').write_text('test config')
            packages = [key.removeprefix('PACKAGE_') for key in verify.REQUIRED if key.startswith('PACKAGE_')]
            (out / 'packages.manifest').write_text(''.join(f'{package} - 3.0\n' for package in packages))
            for suffix in ['generic-ext4-combined.img.gz', 'generic-ext4-combined-efi.img.gz']:
                with (out / f'openwrt-x86-64-{suffix}').open('wb') as image:
                    image.write(b'firmware')
                    image.truncate(5_000_000)
            build = tree / 'build_dir/target-test'
            markers = {
                'linux-test/linux-test/net/netfilter/nf_nat_core.c': 'nat_by_manip_src',
                'linux-test/linux-test/net/netfilter/nft_masq.c': 'fullcone',
                'libnftnl-test/src/expr/fullcone.c': 'fullcone',
                'nftables-json/nftables-test/src/parser_bison.y': 'fullcone',
                'firewall4-test/root/usr/share/ucode/fw4.uc': 'fullcone',
                'luci-app-firewall/htdocs/luci-static/resources/view/firewall/zones.js': 'fullcone_proto',
                'linux-test/linux-test/.config': '\n'.join(
                    f'CONFIG_{key}=y' for key in ['VIRTIO_NET', 'VIRTIO_BLK', 'SCSI_VIRTIO', 'VIRTIO_PCI']),
            }
            for path, content in markers.items():
                target = build / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content)
            (root / 'docs').mkdir()
            (root / 'scripts').mkdir()
            (root / 'scripts/proxmox-import.sh').write_text('')
            with mock.patch.object(verify, 'ROOT', root), mock.patch.object(sources, 'ROOT', root), \
                 mock.patch.object(verify, 'PATCHES', {}), mock.patch.object(verify, 'config'):
                verify.artifacts(ROOT / 'sources.lock.json')
                dist = root / 'dist'
                manifest = json.loads((dist / 'build-manifest.json').read_text())
                lock = sources.load(ROOT / 'sources.lock.json')
                self.assertEqual(manifest['release_name'], sources.build_name(lock))
                self.assertEqual(manifest['release_tag'], sources.build_id(lock))
                sums = dict(line.split('  ', 1)[::-1] for line in (dist / 'sha256sums').read_text().splitlines())
                for suffix in ['generic-ext4-combined.img.gz', 'generic-ext4-combined-efi.img.gz']:
                    original = f'openwrt-x86-64-{suffix}'
                    versioned = f"{manifest['release_name']}-x86-64-{suffix}"
                    self.assertEqual(sums[original], sums[versioned])
                    self.assertEqual(sums[versioned], sources.sha((dist / versioned).read_bytes()))

if __name__ == '__main__':
    unittest.main()

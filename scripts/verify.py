#!/usr/bin/env python3
"""Fail closed on dropped config, missing patched components and release assets."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from sources import ROOT, build_id, build_name, load, PATCHES, sha

REQUIRED = ['TARGET_x86', 'TARGET_x86_64', 'TARGET_x86_64_DEVICE_generic',
            'TARGET_ROOTFS_EXT4FS', 'GRUB_IMAGES', 'GRUB_EFI_IMAGES',
            'PACKAGE_luci', 'PACKAGE_luci-app-firewall', 'PACKAGE_firewall4',
            'PACKAGE_nftables-json', 'PACKAGE_kmod-nft-nat',
            'PACKAGE_kmod-nf-conntrack-netlink']
REQUIRED += ['PACKAGE_' + package for package in (
    'dnsmasq-full',
    'smartdns',
    'luci-app-smartdns',
    'ttyd',
    'luci-app-ttyd',
    'qemu-ga',
    'virtio-console-helper',
    'blkid',
    'losetup',
    'parted',
    'resize2fs',
    'rpcd-mod-rpcsys',
    'tcpdump',
    'mwan3',
    'luci-app-mwan3',
    'acme-acmesh-dnsapi',
    'luci-app-acme',
    'luci-app-uhttpd',
    'px5g-mbedtls',
)]

def config(path):
    lines = Path(path).read_text().splitlines()
    missing = [key for key in REQUIRED if f'CONFIG_{key}=y' not in lines]
    if missing:
        raise ValueError('Required build options dropped: ' + ', '.join(missing))
    if 'CONFIG_PACKAGE_dnsmasq_full_nftset=y' not in lines:
        raise ValueError('dnsmasq-full must be built with nftset support')
    if 'CONFIG_PACKAGE_dnsmasq=y' in lines or 'CONFIG_PACKAGE_dnsmasq-dhcpv6=y' in lines:
        raise ValueError('Only dnsmasq-full may be included in the image')

def copy_images(out, dist, name):
    for suffix in ['generic-ext4-combined.img.gz', 'generic-ext4-combined-efi.img.gz']:
        images = list(out.glob('*-' + suffix))
        if len(images) != 1 or images[0].stat().st_size < 5_000_000:
            raise ValueError('Missing/invalid image: ' + suffix)
        shutil.copy2(images[0], dist / images[0].name)
        shutil.copy2(images[0], dist / f'{name}-x86-64-{suffix}')

def artifacts(lock_path):
    lock = load(lock_path)
    tree = ROOT / 'work/openwrt'
    config(tree / '.config')
    out = tree / 'bin/targets/x86/64'
    manifest_files = list(out.glob('*.manifest'))
    if not manifest_files:
        raise ValueError('OpenWrt package manifest missing')
    required_packages = {
        key.removeprefix('PACKAGE_') for key in REQUIRED if key.startswith('PACKAGE_')
    }
    required_packages.update(
        (ROOT / 'config/ow-vm-packages.txt').read_text().split()
    )
    for manifest in manifest_files:
        packages = dict(line.split(' - ', 1) for line in manifest.read_text().splitlines() if line)
        if 'luci-app-attendedsysupgrade' in packages:
            raise ValueError(f'{manifest.name} includes the stock Attended Sysupgrade UI')
        missing = required_packages - packages.keys()
        if missing:
            raise ValueError(f'{manifest.name} lacks: ' + ', '.join(sorted(missing)))
        conflicting_dnsmasq = {'dnsmasq', 'dnsmasq-dhcpv6'} & packages.keys()
        if conflicting_dnsmasq:
            raise ValueError(f'{manifest.name} contains conflicting DNS packages: '
                             + ', '.join(sorted(conflicting_dnsmasq)))
        if not packages['mwan3'].startswith('3.'):
            raise ValueError(f'{manifest.name} does not contain nftables mwan3')
    # Check prepared sources, not just copied patch files.
    markers = {
        'target-*/linux-*/linux-*/net/netfilter/nf_nat_core.c': 'nat_by_manip_src',
        'target-*/linux-*/linux-*/net/netfilter/nft_masq.c': 'fullcone',
        'target-*/libnftnl-*/src/expr/fullcone.c': 'fullcone',
        'target-*/nftables-json/nftables-*/src/parser_bison.y': 'fullcone',
        'target-*/firewall4-*/root/usr/share/ucode/fw4.uc': 'fullcone',
        'target-*/luci-app-firewall/htdocs/luci-static/resources/view/firewall/zones.js': 'fullcone_proto',
    }
    for pattern, marker in markers.items():
        matches = list((tree / 'build_dir').glob(pattern))
        if not matches or not all(marker in p.read_text() for p in matches):
            raise ValueError('Missing patched source marker: ' + pattern)
    kernel_configs = list((tree / 'build_dir').glob('target-*/linux-*/linux-*/.config'))
    if len(kernel_configs) != 1:
        raise ValueError('Expected one compiled kernel configuration')
    kernel_lines = kernel_configs[0].read_text().splitlines()
    for key in ['VIRTIO_NET', 'VIRTIO_BLK', 'SCSI_VIRTIO', 'VIRTIO_PCI']:
        if f'CONFIG_{key}=y' not in kernel_lines:
            raise ValueError('Required built-in VirtIO driver missing: ' + key)
    dist = ROOT / 'dist'
    dist.mkdir(exist_ok=False)
    name = build_name(lock)
    copy_images(out, dist, name)
    for path in manifest_files + list(out.glob('*.buildinfo')):
        shutil.copy2(path, dist / path.name)
    shutil.copy2(tree / '.config', dist / 'build.config')
    shutil.copy2(lock_path, dist / 'sources.lock.json')
    with tarfile.open(dist / 'documentation.tar.gz', 'w:gz') as archive:
        archive.add(ROOT / 'docs', arcname='docs')
    with tarfile.open(dist / 'sonic-patches.tar.gz', 'w:gz') as archive:
        for source in PATCHES:
            archive.add(ROOT / 'work/sonic' / source, arcname=source)
    shutil.copy2(ROOT / 'scripts/proxmox-import.sh', dist / 'proxmox-import.sh')
    manifest = dict(sources=lock, release_name=name, release_tag=build_id(lock),
                    pipeline_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
                    config_sha256=sha((tree / '.config').read_bytes()),
                    runner='ubuntu-24.04', runtime_tested=False,
                    verification='Compiled with prepared-source and package checks; VM boot and external NAT tests pending')
    (dist / 'build-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    # All distributed files, including documentation, are covered.
    files = sorted(p for p in dist.rglob('*') if p.is_file())
    (dist / 'sha256sums').write_text(''.join(f'{sha(p.read_bytes())}  {p.relative_to(dist).as_posix()}\n' for p in files))

if __name__ == '__main__':
    {'config': config, 'artifacts': artifacts}[sys.argv[1]](sys.argv[2])

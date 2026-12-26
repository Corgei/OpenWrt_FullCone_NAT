#!/usr/bin/env python3
"""Resolve immutable inputs, verify them, stage the reviewed SONiC integration."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
OPENWRT = 'https://github.com/openwrt/openwrt.git'
SONIC = 'https://github.com/mufeng05/openwrt-sonic-fullcone.git'
MWAN3_PACKAGES = {
    'core': ('https://github.com/dl12345/mwan3.git', 'packages/net/mwan3'),
    'luci': ('https://github.com/dl12345/luci-app-mwan3.git', 'luci/applications/luci-app-mwan3'),
}
# Explicit integration contract: upstream layout changes require review.
PATCHES = {
    'kernel/984-add-sonic-fullcone-support.patch': 'target/linux/generic/hack-{kernel}',
    'kernel/985-add-sonic-fullcone-to-ipt.patch': 'target/linux/generic/hack-{kernel}',
    'kernel/986-add-sonic-fullcone-to-nft.patch': 'target/linux/generic/hack-{kernel}',
    'kernel/987-sonic-fullcone-fix-races-and-drops.patch': 'target/linux/generic/hack-{kernel}',
    'patches/libnftnl/001-libnftnl-add-fullcone-expression-support.patch': 'package/libs/libnftnl/patches',
    'patches/nftables/002-nftables-add-fullcone-expression-support.patch': 'package/network/utils/nftables/patches',
    'patches/nftables/003-nftables-handle-fullcone-in-json-parser-and-optimizer.patch': 'package/network/utils/nftables/patches',
    'firewall/firewall4/001-sonic-fullcone.patch': 'package/network/config/firewall4/patches',
    'patches/luci-app-firewall/001-add-fullcone-options.patch': 'feeds/luci/applications/luci-app-firewall/patches',
}

def run(*args, cwd=None):
    return subprocess.check_output(args, cwd=cwd, text=True).strip()

def download(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'OpenWrt-FullCone-builder'})
    with urllib.request.urlopen(req, timeout=90) as response:
        return response.read()

def sha(data):
    return hashlib.sha256(data).hexdigest()

def raw(repo, commit, path):
    assert re.fullmatch('[0-9a-f]{40}', commit), 'Non-immutable commit'
    return download(f'https://raw.githubusercontent.com/{repo}/{commit}/{path}')

def resolve_commit(url, ref):
    rows = run('git', 'ls-remote', url, ref, ref + '^{}').splitlines()
    refs = dict(row.split()[::-1] for row in rows)
    value = refs.get(ref + '^{}', refs.get(ref))
    if not value or not re.fullmatch('[0-9a-f]{40}', value):
        raise ValueError(f'Cannot resolve {url} {ref}')
    return value

def parse_feeds(data):
    feeds = []
    for line in data.decode().splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        match = re.fullmatch(r'src-git(?:-full)? (\w+) (https://\S+)\^([0-9a-f]{40})', line)
        if not match:
            raise ValueError('Unpinned/unsupported upstream feed: ' + line)
        name, url, commit = match.groups()
        feeds.append(dict(name=name, url=url, commit=commit))
    if 'luci' not in [f['name'] for f in feeds]:
        raise ValueError('LuCI feed missing')
    return feeds

def sonic_source():
    url = 'https://api.github.com/repos/mufeng05/openwrt-sonic-fullcone/releases/latest'
    try:
        tag = json.loads(download(url))['tag_name']
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        return resolve_commit(SONIC, 'refs/heads/master')
    return resolve_commit(SONIC, 'refs/tags/' + tag)

def discover(mwan3):
    version = json.loads(download('https://downloads.openwrt.org/.versions.json'))['stable_version']
    if not re.fullmatch(r'\d{2}\.\d{2}\.\d+', version):
        raise ValueError('Stable metadata is not a final release')
    ow = resolve_commit(OPENWRT, 'refs/tags/v' + version)
    sonic = sonic_source()
    # Tags include releases on older commits as well as updates to master.
    tags = '\n'.join(sorted(run('git', 'ls-remote', '--tags', SONIC).splitlines()))
    feeds_data = raw('openwrt/openwrt', ow, 'feeds.conf.default')
    return dict(schema=1, mwan3=mwan3, openwrt=dict(version=version, commit=ow),
                sonic=dict(commit=sonic, tags_sha256=sha(tags.encode())),
                feeds=parse_feeds(feeds_data), feeds_conf_sha256=sha(feeds_data),
                patches={p: sha(raw('mufeng05/openwrt-sonic-fullcone', sonic, p)) for p in PATCHES})

def load(path):
    lock = json.loads(Path(path).read_text())
    if lock['schema'] != 1 or set(lock['patches']) != set(PATCHES):
        raise ValueError('Unsupported lock / integration layout')
    if set(lock['mwan3']) != set(MWAN3_PACKAGES):
        raise ValueError('Expected pinned nftables mwan3 core and LuCI sources')
    for c in [*lock['mwan3'].values(), lock['openwrt']['commit'], lock['sonic']['commit']] + [f['commit'] for f in lock['feeds']]:
        if not re.fullmatch('[0-9a-f]{40}', c):
            raise ValueError('Every source must be a full Git commit')
    return lock

def build_id(lock):
    digest = sha(json.dumps(lock, sort_keys=True).encode())[:12]
    code = run('git', 'rev-parse', 'HEAD')[:8]
    return f"owrt-{lock['openwrt']['version']}-{digest}-{code}"

def build_name(lock):
    version = lock['openwrt']['version']
    internal = os.environ.get('RELEASE_VERSION')
    if internal is None:
        internal = (ROOT / 'config/release-version').read_text().strip()
    if not re.fullmatch(r'\d{2}\.\d{2}\.\d+', version):
        raise ValueError('Invalid OpenWrt release version')
    if not re.fullmatch(r'v(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)', internal):
        raise ValueError('Internal release version must be vMAJOR.MINOR')
    return f'openwrt-{version}-{internal}'

def checkout(url, commit, dest):
    if dest.exists():
        raise ValueError(f'Refusing to reuse nonempty worktree: {dest}')
    dest.mkdir(parents=True)
    run('git', 'init', str(dest))
    run('git', '-C', str(dest), 'config', 'core.autocrlf', 'false')
    run('git', '-C', str(dest), 'remote', 'add', 'origin', url)
    run('git', '-C', str(dest), 'fetch', '--depth=1', 'origin', commit)
    run('git', '-C', str(dest), 'checkout', '--detach', 'FETCH_HEAD')
    assert run('git', '-C', str(dest), 'rev-parse', 'HEAD') == commit

def stage_mwan3(lock):
    work = ROOT / 'work'
    for name, (url, feed_path) in MWAN3_PACKAGES.items():
        destination = work / 'openwrt/feeds' / feed_path
        if not (destination / 'Makefile').is_file():
            raise ValueError(f'Upstream feed layout changed: {feed_path}')
        destination.rename(work / ('stock-mwan3-' + name))
        checkout(url, lock['mwan3'][name], destination)
    # PKG_BUILD_DEPENDS uses the OpenWrt package directory name.
    makefile = work / 'openwrt/feeds/packages/net/mwan3/Makefile'
    recipe = makefile.read_text()
    makefile.write_text(recipe.replace(
        'PKG_BUILD_DEPENDS:=libnetfilter_conntrack ',
        'PKG_BUILD_DEPENDS:=libnetfilter-conntrack ',
    ))

def stage(lock, tree, sonic):
    assert run('git', '-C', str(tree), 'rev-parse', 'HEAD') == lock['openwrt']['commit']
    assert run('git', '-C', str(sonic), 'rev-parse', 'HEAD') == lock['sonic']['commit']
    feeds_data = (tree / 'feeds.conf.default').read_bytes()
    assert sha(feeds_data) == lock['feeds_conf_sha256'], 'Upstream feed manifest differs'
    assert parse_feeds(feeds_data) == lock['feeds'], 'Feed lock differs'
    kernel_mk = (tree / 'target/linux/x86/Makefile').read_text()
    kernel = re.search(r'^KERNEL_PATCHVER:=(\S+)', kernel_mk, re.M).group(1)
    if kernel not in ('6.6', '6.12', '6.18'):
        raise ValueError('Unreviewed kernel: ' + kernel)
    kernel_config = (tree / f'target/linux/x86/64/config-{kernel}').read_text().splitlines()
    for key in ['VIRTIO_NET', 'VIRTIO_BLK', 'SCSI_VIRTIO', 'VIRTIO_PCI']:
        if f'CONFIG_{key}=y' not in kernel_config:
            raise ValueError('Review x86/64 built-in driver: ' + key)
    for feed in lock['feeds']:
        assert run('git', '-C', str(tree / 'feeds' / feed['name']), 'rev-parse', 'HEAD') == feed['commit']
    for source, destination in PATCHES.items():
        patch = sonic / source
        assert sha(patch.read_bytes()) == lock['patches'][source], 'Patch digest differs: ' + source
        directory = tree / destination.format(kernel=kernel)
        # Missing components must fail, never silently skip.
        parent = directory if source.startswith('kernel/') else directory.parent
        if not parent.is_dir():
            raise ValueError('Required component missing: ' + str(parent))
        directory.mkdir(exist_ok=True)
        target = directory / patch.name
        if target.exists():
            raise ValueError('Patch collision: ' + str(target))
        shutil.copyfile(patch, target)
    nftnl = tree / 'package/libs/libnftnl/Makefile'
    text = nftnl.read_text()
    if re.search(r'^PKG_FIXUP[:+?]?=', text, re.M):
        raise ValueError('libnftnl PKG_FIXUP changed: review before adapting')
    marker = 'include $(INCLUDE_DIR)/package.mk'
    assert text.count(marker) == 1
    nftnl.write_text(text.replace(marker, 'PKG_FIXUP:=autoreconf\n\n' + marker))
    return kernel

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['discover', 'checkout', 'stage', 'stage-mwan3', 'id', 'name'])
    parser.add_argument('--lock', default='sources.lock.json')
    args = parser.parse_args()
    if args.command == 'discover':
        Path(args.lock).write_text(json.dumps(discover(load(args.lock)['mwan3']), indent=2) + '\n')
        return
    lock = load(args.lock)
    if args.command == 'id':
        print(build_id(lock))
    elif args.command == 'name':
        print(build_name(lock))
    elif args.command == 'checkout':
        checkout(OPENWRT, lock['openwrt']['commit'], ROOT / 'work/openwrt')
        checkout(SONIC, lock['sonic']['commit'], ROOT / 'work/sonic')
    elif args.command == 'stage-mwan3':
        stage_mwan3(lock)
    else:
        print('Staged kernel ' + stage(lock, ROOT / 'work/openwrt', ROOT / 'work/sonic'))

if __name__ == '__main__':
    main()

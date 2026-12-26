#!/usr/bin/env python3
"""Choose an internal version without changing existing release identities."""
import argparse
import json
from pathlib import Path
import re

import sources


def resolve(lock, tag, pages):
    version = lock['openwrt']['version']
    if not re.fullmatch(r'\d{2}\.\d{2}\.\d+', version):
        raise ValueError('Invalid OpenWrt release version')
    if not isinstance(pages, list) or not all(isinstance(page, list) for page in pages):
        raise ValueError('Expected paginated GitHub releases')
    pattern = re.compile(rf'(?:owrt|openwrt)-{re.escape(version)}-v(0|[1-9]\d*)\.(0|[1-9]\d*)')
    used = {}
    existing = None
    for release in (item for page in pages for item in page):
        release_tag = release['tag_name']
        name = release['name']
        match = pattern.fullmatch(name) if isinstance(name, str) else None
        if (release_tag == tag or release_tag.startswith(f'owrt-{version}-')) and not match:
            raise ValueError(f'Cannot determine internal version for release {release_tag}')
        if not match:
            continue
        internal = tuple(map(int, match.groups()))
        if internal in used:
            raise ValueError(f'Duplicate internal version in {used[internal]} and {release_tag}')
        used[internal] = release_tag
        if release_tag == tag:
            existing = internal
    if existing is not None:
        major, minor = existing
        return {'exists': True, 'version': f'v{major}.{minor}'}
    major, minor = max(used) if used else (1, -1)
    return {'exists': False, 'version': f'v{major}.{minor + 1}'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--lock', required=True)
    parser.add_argument('--releases', required=True)
    args = parser.parse_args()
    lock = sources.load(args.lock)
    pages = json.loads(Path(args.releases).read_text(encoding='utf-8'))
    print(json.dumps(resolve(lock, sources.build_id(lock), pages)))


if __name__ == '__main__':
    main()

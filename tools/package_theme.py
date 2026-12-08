#!/usr/bin/env python3
"""Package the current generated theme without Git, network access, or dependencies."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import posixpath
import re
import sys
from urllib.parse import quote, urlsplit
from zipfile import ZipFile, ZipInfo, ZIP_STORED

from build_theme import BuildError, ROOT, render
from build_install import render_install, theme_version


FILES = ('nagame-theme.html', 'README.md', 'LICENSE.txt', 'CHANGELOG.md')
BUNDLED_FILES = frozenset((*FILES, 'install.html', 'SHA256SUMS'))
INLINE_LINK = re.compile(r'(\]\(\s*)(<[^>\n]*>|[^\s)]+)')
REFERENCE_LINK = re.compile(r'(?m)^([ \t]{0,3}\[[^\]\n]+\]:[ \t]*)(<[^>\n]*>|[^\s]+)')


def rewrite_links(readme: str, source_ref: str) -> str:
    base = 'https://github.com/metasta/nagame/blob/' + quote(source_ref, safe='') + '/'

    def replace(match: re.Match[str]) -> str:
        destination = match[2]
        angled = destination.startswith('<') and destination.endswith('>')
        target = destination[1:-1] if angled else destination
        parts = urlsplit(target)
        if parts.scheme or parts.netloc or not parts.path or parts.path.startswith('/'):
            return match[0]
        path = posixpath.normpath(parts.path)
        if path in BUNDLED_FILES:
            return match[0]
        if path == '..' or path.startswith('../'):
            raise ValueError('README link escapes the repository: ' + target)
        target = base + quote(path, safe='/%')
        if parts.query:
            target += '?' + parts.query
        if parts.fragment:
            target += '#' + parts.fragment
        return match[1] + ('<' + target + '>' if angled else target)

    return REFERENCE_LINK.sub(replace, INLINE_LINK.sub(replace, readme))


def package(output_dir: Path, source_ref: str) -> Path:
    if not source_ref.strip() or any(character in source_ref for character in '\r\n'):
        raise ValueError('source-ref must be a nonempty commit or tag')
    generated = render()
    if (ROOT / 'nagame-theme.html').read_bytes() != generated:
        raise ValueError('Generated HTML is stale; run python3 tools/build_theme.py first')
    version = theme_version(generated)
    name = 'nagame-' + version
    payload = {filename: (ROOT / filename).read_bytes() for filename in FILES if filename != 'nagame-theme.html'}
    payload['nagame-theme.html'] = generated
    payload['install.html'] = render_install(generated, version, source_ref)
    payload['README.md'] = rewrite_links(payload['README.md'].decode('utf-8'), source_ref).encode('utf-8')
    payload['SHA256SUMS'] = ''.join(
        hashlib.sha256(payload[filename]).hexdigest() + '  ' + filename + '\n'
        for filename in sorted(payload)
    ).encode('ascii')
    directory = output_dir / name
    directory.mkdir(parents=True, exist_ok=True)
    if set(path.name for path in directory.iterdir()) - payload.keys():
        raise ValueError('The package directory contains unrelated files: ' + str(directory))
    for filename in sorted(payload):
        (directory / filename).write_bytes(payload[filename])
    archive = output_dir / (name + '.zip')
    # Stored entries avoid compression-library differences across environments.
    with ZipFile(archive, 'w', compression=ZIP_STORED) as zipped:
        for filename in sorted(payload):
            entry = ZipInfo(name + '/' + filename, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            zipped.writestr(entry, payload[filename])
    return archive


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--source-ref', required=True, help='Commit or tag used for nonbundled README links.')
    args = parser.parse_args()
    try:
        archive = package(args.output_dir, args.source_ref)
    except (BuildError, OSError, UnicodeError, ValueError) as error:
        print('FAIL: ' + str(error), file=sys.stderr)
        return 1
    print(archive)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

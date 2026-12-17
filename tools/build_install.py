#!/usr/bin/env python3
"""Build a standalone theme-copy page without running or rewriting the theme."""

from __future__ import annotations

import argparse
import base64
import html
from pathlib import Path
import re
import sys
from urllib.parse import quote

from build_theme import BuildError, ROOT, render as render_theme


SOURCE = Path(__file__).resolve().parent / 'install_page'
VERSION = re.compile(rb'<!--\s*nagame v([A-Za-z0-9][A-Za-z0-9._+-]*)\s')
PLACEHOLDER = re.compile(r'@@([A-Z][A-Z0-9_]*)@@')


def theme_version(theme: bytes) -> str:
    theme.decode('utf-8')
    versions = VERSION.findall(theme)
    if len(versions) != 1:
        raise ValueError('Expected exactly one nagame version comment')
    return versions[0].decode('ascii')


def render_install(theme: bytes, version: str, source_ref: str) -> bytes:
    """Return deterministic HTML with an inert byte payload and readable source."""
    text = theme.decode('utf-8')
    if theme_version(theme) != version:
        raise ValueError('Installer version does not match the generated theme')
    if not source_ref.strip() or any(character in source_ref for character in '\r\n\0'):
        raise ValueError('source-ref must be a nonempty commit or tag')
    base = 'https://github.com/metasta/nagame/blob/' + quote(source_ref, safe='') + '/'
    style = (SOURCE / 'style.css').read_text(encoding='utf-8')
    script = (SOURCE / 'copy.js').read_text(encoding='utf-8')
    if '</style' in style.lower() or '</script' in script.lower():
        raise ValueError('Installer source contains an unsafe closing tag')
    replacements = {
        'VERSION': html.escape(version, quote=True),
        'RELEASE_STATUS': '配布候補' if re.search(r'(?:^|[.-])rc(?:[.-]|$)', version) else '配布版',
        'SETTINGS_URL': html.escape(base + 'README.md#' + quote('テーマの設定'), quote=True),
        'CHANGES_URL': html.escape(base + 'CHANGELOG.md', quote=True),
        'SOURCE_URL': html.escape(base + 'nagame-theme.html', quote=True),
        'LICENSE_URL': html.escape(base + 'LICENSE.txt', quote=True),
        'STYLE': style,
        'SCRIPT': script,
        'THEME_SOURCE': html.escape(text, quote=False),
        'THEME_BASE64': base64.b64encode(theme).decode('ascii'),
    }
    template = (SOURCE / 'template.html').read_text(encoding='utf-8')
    if set(PLACEHOLDER.findall(template)) != replacements.keys():
        raise ValueError('Installer template placeholders do not match its inputs')
    # One substitution pass never interprets placeholder-looking theme content.
    rendered = PLACEHOLDER.sub(lambda match: replacements[match[1]], template)
    return rendered.encode('utf-8')


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--source-ref', required=True, help='Commit or tag for pinned guide/source links.')
    args = parser.parse_args(argv)
    try:
        theme = render_theme()
        if (ROOT / 'nagame-theme.html').read_bytes() != theme:
            raise ValueError('Generated HTML is stale; run python3 tools/build_theme.py first')
        result = render_install(theme, theme_version(theme), args.source_ref)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        if not args.output.is_file() or args.output.read_bytes() != result:
            args.output.write_bytes(result)
    except (BuildError, OSError, UnicodeError, ValueError) as error:
        print('FAIL: ' + str(error), file=sys.stderr)
        return 1
    print(args.output)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

#!/usr/bin/env python3
"""Build the single-file Tumblr theme from UTF-8 source fragments.

Includes preserve bytes: this builder does not minify or rewrite HTML, CSS,
JavaScript, Tumblr variables, whitespace, or line endings.
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'src'
OUTPUT = ROOT / 'nagame-theme.html'
ENTRY = 'theme.html'
REQUIRED = frozenset({'theme.css', 'appearance-init.js', 'appearance-controls.js', 'typesetting.js'})
INCLUDE = re.compile(rb'<!--\s*nagame:include\s+([^\s<>]+)\s*-->')
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_./-]*\Z')
MARKER = b'nagame:include'
SUFFIXES = frozenset({'.html', '.css', '.js'})


class BuildError(ValueError):
    """A source reference is missing, unsafe, ambiguous, or incomplete."""


def render(source_dir: Path = SOURCE) -> bytes:
    source_dir = Path(source_dir).resolve()
    used: Counter[Path] = Counter()

    def location(path: Path) -> str:
        return path.relative_to(source_dir).as_posix()

    def expand(path: Path, ancestors: tuple[Path, ...] = ()) -> bytes:
        path = path.resolve()
        if not path.is_relative_to(source_dir):
            raise BuildError('Include escapes the source directory')
        if path in ancestors:
            chain = ' -> '.join(location(item) for item in (*ancestors, path))
            raise BuildError('Circular include: ' + chain)
        if path.suffix not in SUFFIXES or not path.is_file():
            raise BuildError('Missing or unsupported source: ' + location(path))
        used[path] += 1
        if used[path] > 1:
            raise BuildError('Source included more than once: ' + location(path))
        try:
            data = path.read_bytes()
            data.decode('utf-8')
        except (OSError, UnicodeError) as error:
            raise BuildError('Cannot read UTF-8 source: ' + location(path)) from error

        def include(match: re.Match[bytes]) -> bytes:
            try:
                name = match[1].decode('ascii')
            except UnicodeError as error:
                raise BuildError('Include paths must use ASCII characters') from error
            if not NAME.fullmatch(name):
                raise BuildError('Invalid include path in ' + location(path))
            return expand(path.parent / name, (*ancestors, path))

        result = INCLUDE.sub(include, data)
        if MARKER in result:
            raise BuildError('Unresolved or malformed include in ' + location(path))
        return result

    result = expand(source_dir / ENTRY)
    missing = sorted(name for name in REQUIRED if source_dir / name not in used)
    if missing:
        raise BuildError('Required source omitted: ' + ', '.join(missing))
    available = set()
    for path in source_dir.rglob('*'):
        if not path.is_file() or path.suffix not in SUFFIXES:
            continue
        path = path.resolve()
        if not path.is_relative_to(source_dir):
            raise BuildError('Source symlink escapes the source directory')
        available.add(path)
    orphaned = sorted(location(path) for path in available - used.keys())
    if orphaned:
        raise BuildError('Unreferenced source: ' + ', '.join(orphaned))
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail if the selected output is missing or stale; do not write it.')
    parser.add_argument('--output', type=Path, default=OUTPUT, help='Generated HTML path (default: repository nagame-theme.html).')
    args = parser.parse_args(argv)
    try:
        generated = render()
        if args.check:
            if not args.output.is_file() or args.output.read_bytes() != generated:
                print('FAIL: missing or stale generated theme: ' + str(args.output), file=sys.stderr)
                return 1
            print('PASS: generated theme is current: ' + str(args.output))
        else:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            if not args.output.is_file() or args.output.read_bytes() != generated:
                args.output.write_bytes(generated)
            print('Built ' + str(args.output) + ' (' + str(len(generated)) + ' bytes)')
    except (BuildError, OSError) as error:
        print('FAIL: ' + str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

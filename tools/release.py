"""Prepare a dated release locally."""
from __future__ import annotations

import argparse
from datetime import date, datetime
import re
import subprocess
import sys

from build_install import VERSION, theme_version
from build_theme import BuildError, ROOT, render

ENTRY = ROOT / 'src/theme.html'
HTML = ROOT / 'nagame-theme.html'
HISTORY = ROOT / 'CHANGELOG.md'
NEXT = '次の版'
NUMBER = re.compile(r'([0-9]{4}\.[0-9]{2}\.[0-9]{2})(?:\.([1-9][0-9]*))?')


def order(number: str) -> tuple[date, int]:
    match = NUMBER.fullmatch(number)
    if not match:
        raise ValueError(f'版番号を確認してください　{number}')
    return datetime.strptime(match[1], '%Y.%m.%d').date(), int(match[2] or 0)


def next_number(current: str, day: date) -> str:
    previous, serial = order(current)
    if day < previous:
        raise ValueError('前の版より古い日付です。')
    return day.strftime('%Y.%m.%d') + (f'.{serial + 1}' if day == previous else '')


def section(history: str, heading: str) -> str:
    parts = re.split(r'^## (.+?)[ \t]*$', history, flags=re.M)
    headings = parts[1::2]
    if headings.count(heading) != 1:
        raise ValueError(f'CHANGELOG.md に「## {heading}」を一つ記入してください。')
    index = headings.index(heading)
    if any(h == NEXT or NUMBER.fullmatch(h) for h in headings[:index]):
        raise ValueError('新しい版の記録を過去の版より上に置いてください。')
    body = parts[2 + 2 * index].strip()
    if not re.sub(r'(?m)^#+ .*$', '', body).strip():
        raise ValueError(f'「## {heading}」の下に変更点を記入してください。')
    return body


def notes(history: str, number: str) -> str:
    body = section(history, number)
    return (f'{body}\n\n'
            '[長雨の導入](https://metasta.github.io/back-in-type-continued/nagame/#install)'
            'では、ファイルのダウンロードは不要です。\n\n'
            f'オフラインで導入する場合は `nagame-{number}.zip` を展開し、`install.html` を開きます。\n')


def prepare(day: date) -> None:
    original = {p: p.read_bytes() for p in (ENTRY, HISTORY, HTML)}
    source = original[ENTRY]
    history = original[HISTORY].decode()
    number = next_number(theme_version(source), day)
    section(history, NEXT)
    updated = re.sub(r'^## 次の版[ \t]*$', f'## {number}', history, flags=re.M)
    notes(updated, number)
    start, end = VERSION.search(source).span(1)
    changes = {ENTRY: source[:start] + number.encode() + source[end:], HISTORY: updated.encode()}
    try:
        for path, content in changes.items():
            path.write_bytes(content)
        changes[HTML] = render()
        HTML.write_bytes(changes[HTML])
        subprocess.run(['./nagame', 'check'], cwd=ROOT, check=True)
    except (Exception, KeyboardInterrupt):
        for path, content in changes.items():
            if path.read_bytes() == content:
                path.write_bytes(original[path])
        raise
    print(f'長雨 v{number} の準備ができました。GitHub Desktop で差分を確認し、'
          '変更したソースと版番号、更新履歴、生成したHTMLをまとめてコミットしてください。')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    commands.add_parser('prepare').add_argument('--date', type=date.fromisoformat, default=date.today())
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare(args.date)


if __name__ == '__main__':
    try:
        main()
    except (BuildError, OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))

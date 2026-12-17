#!/usr/bin/env python3
"""Compare audio title/UI typography through the actual theme, without deployment.

python3 tools/audio_design_preview.py --audio-file /path/to/audio.mp3 --output-dir preview/audio-design
"""
from __future__ import annotations

import argparse
from html import escape
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
ADOPTED_MARKER = 'Adopted typography: audio, answers and NPF.'
SERIF_TITLE_CSS = '''body[data-audio-design="serif"] .post .media-block > figure.npf-audio .audio-heading {
  font: 300 1.25rem/1.5 var(--font-reading);
}
'''
VARIANTS = {
    'ui': ('', 'UI書体で統一', '題名・曲名・作者情報を横組みのUI書体に揃え、操作部とひとまとまりにします。'),
    'serif': ('serif', '題名だけ明朝体', '配置は同じです。題名だけを明朝体にして、作品名と操作部の役割を分けています。'),
    'current': ('current', '変更前', '題名が枠外の独立した縦組みで、音声情報が中央揃えの明朝体になっている現在の表示です。'),
}
ADOPTED_VARIANTS = {
    'ui': ('', '採用版（UI書体）', '現在の採用版です。題名・曲名・作者情報を横組みのUI書体に揃え、操作部とひとまとまりにしています。'),
    'serif': ('serif', '題名だけ明朝体', '採用版の配置を保ち、題名の書体だけを明朝体に変えた比較案です。'),
    'current': ('current', '採用前', '採用前に保存したテーマの表示です。題名が枠外の独立した縦組みで、音声情報が中央揃えの明朝体になっています。'),
}


def design_template(template: str, mode: str, source_root: Path = ROOT) -> str:
    if ADOPTED_MARKER in template:
        if mode == 'current':
            baseline = source_root / 'tools/fixtures/adopted-baseline.html'
            if not baseline.is_file():
                raise FileNotFoundError('Adopted theme comparison requires the pre-adoption baseline: ' + str(baseline))
            previous = baseline.read_text()
            if ADOPTED_MARKER in previous:
                raise ValueError('The pre-adoption baseline contains the adoption marker: ' + str(baseline))
            return previous
        if mode == 'serif':
            if '</style>' not in template:
                raise ValueError('The adopted theme is missing its style closing tag')
            return template.replace('</style>', SERIF_TITLE_CSS + '\n</style>', 1)
        return template
    if mode == 'current':
        return template
    fixtures = source_root / 'tools/fixtures/audio-ui'
    css = (fixtures / 'prototype.css').read_text()
    insertion = (fixtures / 'integrate-heading.js').read_text()
    anchor = '      if (trail || media || nestedMedia) {'
    if template.count(anchor) != 1:
        raise ValueError('The theme prepare() media boundary has changed')
    template = template.replace(anchor, insertion + anchor)
    template = template.replace('</style>', css + '\n</style>', 1)
    return template


def build(source_root: Path, output: Path, audio_file: Path, payload_file: Path | None) -> None:
    source_root = source_root.resolve()
    sys.path.insert(0, str(source_root / 'tools'))
    import audio_preview
    theme = (source_root / 'nagame-theme.html').read_text()
    adopted = ADOPTED_MARKER in theme
    variants = ADOPTED_VARIANTS if adopted else VARIANTS
    templates = {mode: design_template(theme, mode, source_root) for mode in variants}
    output.mkdir(parents=True, exist_ok=True)
    for mode, (directory, _, _) in variants.items():
        destination = output / directory
        audio_preview.build(source_root, destination, audio_file, payload_file,
                            template_override=templates[mode])
        for filename in audio_preview.PAGES:
            page = destination / filename
            document = page.read_text()
            document = document.replace('<body ', '<body data-audio-design="' + mode + '" ', 1)
            if adopted and mode == 'serif':
                document = document.replace('音声部分は実テーマとTumblr標準NPFのCSSのみで描画しています。', '音声部分は採用版の実テーマに、題名だけを明朝体へ変えるCSSを加えて描画しています。')
            elif adopted and mode == 'current':
                document = document.replace('音声部分は実テーマとTumblr標準NPFのCSSのみで描画しています。', '音声部分は採用前に保存したテーマとTumblr標準NPFのCSSのみで描画しています。')
            elif not adopted and mode != 'current':
                document = document.replace('音声部分は実テーマとTumblr標準NPFのCSSのみで描画しています。', '音声部分には実テーマをもとにした試作のスタイルと配置処理を適用しています。')
            links = []
            for key, (target, label, _) in variants.items():
                relative = ('' if mode == 'ui' else '../') + (target + '/' if target else '') + filename
                links.append('<a href="' + relative + '"' + (' aria-current="page"' if key == mode else '') + '>' + escape(label) + '</a>')
            comparison = ('現在の採用版（UI書体）と、題名だけを明朝体にした比較案、採用前に保存したテーマを比較しています。' if adopted else '試作です。公開テーマと投稿本文は変更していません。')
            panel = '<aside class="audio-audit audio-design shell"><h2>音声の題名とプレーヤー</h2><nav aria-label="音声UIのデザイン">' + ''.join(links) + '</nav><p>' + variants[mode][2] + '</p><p>' + comparison + '下の見本切り替えで、作者情報・長い曲名・短長の説明文も比較できます。</p></aside>'
            anchor = '<aside class="audio-audit shell">'
            if document.count(anchor) != 1:
                raise ValueError('Audio preview panel has changed')
            document = document.replace(anchor, panel + '\n' + anchor)
            page.write_text(document)
    if adopted:
        (output / 'README-design.txt').write_text('長雨：音声の題名とプレーヤーの比較\n\nindex.html：現在の採用版（UI書体）\nserif/index.html：採用版の題名だけ明朝体\ncurrent/index.html：採用前に保存したテーマ\n\n現在の採用版には比較用のスタイルや配置処理を追加していません。明朝体の比較案は題名の書体だけを変更しています。採用前の表示はtools/fixtures/adopted-baseline.htmlから生成しています。\n\n各案で作者情報・長いメタデータ・旧Audioの短い説明と長い説明・外部SoundCloudを比較できます。素材の出典と権利は各案のREADME.txtおよびassets内を参照してください。\n')
    else:
        (output / 'README-design.txt').write_text('長雨：音声の題名とプレーヤーの試作\n\nindex.html：UI書体で統一\nserif/index.html：題名だけ明朝体\ncurrent/index.html：変更前\n\n各案で作者情報・長いメタデータ・旧Audioの短い説明と長い説明・外部SoundCloudを比較できます。外枠と本文の縦組みは現行のままです。音声の単独見出しだけを枠内へ移し、同一の曲名は重複表示を抑えます。本文と一続きの見出しや、同じ本文範囲に複数の音声がある場合は、見出しを移しません。\n\n公開テーマへの反映はしていません。素材の出典と権利は各案のREADME.txtおよびassets内を参照してください。\n')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, default=ROOT)
    parser.add_argument('--output-dir', type=Path)
    parser.add_argument('--audio-file', type=Path, required=True)
    parser.add_argument('--payload-file', type=Path)
    args = parser.parse_args()
    build(args.source_root, args.output_dir or args.source_root / 'preview/audio-design', args.audio_file, args.payload_file)


if __name__ == '__main__':
    main()

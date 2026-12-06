#!/usr/bin/env python3
"""Render automatic in-band/independent figure placement through the real theme.

python3 tools/figure_auto_preview.py --output-dir preview/figure-auto
Production theme and public blog remain unchanged. A local script measures the
prose before each image group and tests its real column placement, without floats.
"""
from __future__ import annotations
import argparse
from html import escape
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import preview
from figure_flow_preview import DESCRIPTION, TAGS

VARIANTS = {'pair': ('index.html', '2枚組・元の投稿'), 'portrait': ('portrait.html', '縦長1枚'), 'landscape': ('landscape.html', '横長1枚')}


def body_for_variant(body: str, variant: str) -> str:
    if variant == 'pair':
        return body
    columns = re.findall(r'<div class="npf_col">[\s\S]*?</figure></div>', body)
    assert len(columns) == 2
    remove = 1 if variant == 'portrait' else 0
    body = body.replace(columns[remove], '')
    return re.sub(r'<p data-order="credit-' + str(remove + 1) + r'">[\s\S]*?</p>', '', body)


def build(output: Path) -> None:
    fixtures = ROOT / 'tools/fixtures/figure-flow'
    source = ROOT / 'tools/fixtures/figure-auto'
    template = (ROOT / 'nagame-theme.html').read_text()
    guard = "\n    if (container.matches('.post-content') && container.querySelector('.npf-gallery')) return;\n"
    template = template.replace('  function prepare(container) {', '  function prepare(container) {' + guard)
    template = template.replace('https://metasta.github.io/back-in-type-continued/assets/fonts/AsebiMincho2-Light.woff2', 'assets/AsebiMincho2-Light.woff2')
    settings = preview.MetaSettings()
    settings.feed(template)
    context = dict(settings.defaults)
    context.update({
        'select:Font': preview.Raw(next(value for title, value in settings.fonts if title == 'Asebi2')),
        'select:LineLength': '26rem', 'if:InkBleed': '0', 'if:Ink bleed': '0',
        'Title': '長雨', 'Name': 'nagame-theme', 'Description': DESCRIPTION,
        'MetaDescription': '長雨：図版の縮小率による自動配置の試作。',
        'Favicon': 'assets/avatar.svg', 'PortraitURL-96': 'assets/avatar.svg', 'AvatarShape': 'square',
        'RSS': 'https://nagame-theme.tumblr.com/rss', 'BlogURL': './index.html', 'BlogLanguage': 'ja',
        'CopyrightYears': '2014–2026', 'CustomCSS': preview.Raw(''), 'SearchQuery': '',
        '_blocks': {'showtitle': True, 'showdescription': True, 'description': True, 'showavatar': True,
                    'indexpage': False, 'permalinkpage': True, 'postsummary': True, 'permalinkpagination': True},
        '_pages': [], 'PreviousPost': 'https://nagame-theme.tumblr.com/post/835051671995531264',
        'NextPost': 'https://nagame-theme.tumblr.com/post/835051732886290432',
    })
    post = preview.fixtures()[0]
    title = '夏目漱石『草枕』／歌川広重の花鳥画'
    post.update({'_type': 'text', 'Title': '', 'PostTitle': title, 'PostSummary': title,
                 'PostID': '835051721798598656', 'PostType': 'text', 'TagsAsClasses': '',
                 'Permalink': 'https://nagame-theme.tumblr.com/post/835051721798598656',
                 'RelativePermalink': 'https://nagame-theme.tumblr.com/post/835051721798598656',
                 'DayOfMonth': '4', 'DayOfMonthWithZero': '04',
                 'ReplyCount': '0', 'ReblogCount': '0', 'LikeCount': '0', 'NoteCount': '0',
                 '_blocks': {'date': True, 'notreblog': True},
                 '_tags': [{'Tag': tag, 'TagURL': 'https://nagame-theme.tumblr.com/tagged/' + preview.quote(tag)} for tag in TAGS]})
    context['PostSummary'] = title
    css = (source / 'auto.css').read_text()
    script = (source / 'auto.js').read_text()
    output.mkdir(parents=True, exist_ok=True)
    shutil.copytree(fixtures / 'assets', output / 'assets', dirs_exist_ok=True)
    shutil.copy2(ROOT / 'LICENSE.txt', output / 'LICENSE.txt')
    shutil.copy2(source / 'README.txt', output / 'README.txt')
    for variant, (filename, label) in VARIANTS.items():
        post['Body'] = preview.Raw(body_for_variant((fixtures / 'post.html').read_text(), variant))
        context['_posts'] = [post]
        document = preview.render(preview.parse(template), context)
        document = document.replace('<body', '<body data-figure-auto="true"', 1)
        document = document.replace('</head>', '<style>' + preview.NPF_DEFAULT_CSS + '</style><style>' + css + '</style></head>')
        links = ''.join('<a href="' + file + '"' + (' aria-current="page"' if key == variant else '') + '>' + escape(name) + '</a>' for key, (file, name) in VARIANTS.items())
        controls = '''<aside class="figure-comparison shell" aria-label="図版の自動配置の試作">
<h2>図版の自動配置</h2>
<div class="figure-controls"><label for="figure-mode">配置<select id="figure-mode"><option value="auto">縮小率で自動判定</option><option value="independent">常に独立（現行と比較）</option></select></label>
<label for="figure-limit">独立配置に切り替える縮小率<input id="figure-limit" type="range" min="0" max="50" step="5" value="20"><output id="figure-limit-value" for="figure-limit">20%</output></label></div>
<nav class="figure-variants" aria-label="図版の組合せ">''' + links + '''</nav>
<p>設定値以上の縮小が必要なら、次の段へ独立配置します。独立配置の余白は現行と同じです。0%ではすべて独立します。</p>
<p id="figure-result" role="status" aria-live="polite">配置を計算しています…</p>
<details><summary>判定の内訳</summary><p id="figure-calculation"></p><p>基準は段の高さに収まる通常サイズです。画像列の最大幅500px、枠の余白24px、画像間隔8pxを保ちます。</p></details>
</aside>'''
        document = document.replace('<nav class="site-nav shell"', controls + '\n<nav class="site-nav shell"')
        document = document.replace('href="/"', 'href="https://nagame-theme.tumblr.com/"')
        document = document.replace('action="/search"', 'action="https://nagame-theme.tumblr.com/search"')
        document = document.replace('href="/archive"', 'href="https://nagame-theme.tumblr.com/archive"')
        document = re.sub(r'href="(/day/[^\"]*)"', r'href="https://nagame-theme.tumblr.com\1"', document)
        document = re.sub(r'<a class="post_media_photo_anchor" data-big-photo="([^"]+)"', r'<a class="post_media_photo_anchor" href="\1" target="_blank" data-big-photo="\1"', document)
        footer = '''<div class="figure-comparison-footer shell"><p>公開デモをもとにしたローカル試作です。回り込みは行いません。本文内に置く図版も一段の高さを確保し、本文はその左へ続きます。</p><p>2枚組は元の投稿の配列を保っています。縦長1枚・横長1枚は、画像と対応する出典だけを選び替えた比較用の見本です。図版は『草枕』の挿絵ではなく参考図版です。公開テーマへの反映はしていません。</p></div>'''
        document = document.replace('</body>', footer + '<script>' + script + '</script></body>')
        (output / filename).write_text(document)
        print(output / filename)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'preview/figure-auto')
    build(parser.parse_args().output_dir)

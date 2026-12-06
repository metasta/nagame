#!/usr/bin/env python3
"""Compare close and previous vertical link spacing in the actual theme, locally.

python3 tools/link_style_preview.py --output-dir preview/link-spacing
The production theme's link rules are read, never changed by this builder.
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

STYLES = {
    'left': ('index.html', '狭い間隔（.06em）', 'ブログ説明文を含む縦組みのリンク全体で、左側の線を文字へ近づけています。'),
    'previous': ('previous.html', '前の間隔（.2em）', '線は同じく左側です。文字からの追加の離し量だけを、前の比較案と同じ0.2emに戻しています。'),
}
CSS = '''
.link-comparison { margin: 0 auto 1rem; padding: 1rem 0 .75rem; border-bottom: 1px solid var(--rule); color: var(--muted); font: .8125rem/1.7 var(--font-ui); }
.link-comparison h2 { margin: 0 0 .5rem; color: var(--ink); font: 600 .875rem/1.6 var(--font-ui); }
.link-comparison nav { display: flex; flex-wrap: wrap; gap: .4rem; }
.link-comparison nav a { display: block; padding: .25rem .65rem; border: 1px solid var(--rule); border-radius: 3px; color: inherit; text-decoration: none; }
.link-comparison nav a[aria-current] { color: var(--ink); border-color: var(--ink); background: color-mix(in srgb, var(--ink) 5%, var(--paper)); }
.link-comparison p { margin: .5rem 0 0; }
body[data-link-style="previous"] .typeset a,
body[data-link-style="previous"] .site-title a,
body[data-link-style="previous"] .post-date a,
body[data-link-style="previous"] .tags a { text-underline-offset: .2em; }
.link-comparison-footer { padding-top: 1rem; border-top: 1px solid var(--rule); color: var(--muted); font: .75rem/1.8 var(--font-ui); }
@media print { .link-comparison { display: none; } }
'''


def build(output: Path) -> None:
    fixtures = ROOT / 'tools/fixtures/figure-flow'
    template = (ROOT / 'nagame-theme.html').read_text()
    template = template.replace('https://metasta.github.io/back-in-type-continued/assets/fonts/AsebiMincho2-Light.woff2', 'assets/AsebiMincho2-Light.woff2')
    settings = preview.MetaSettings()
    settings.feed(template)
    context = dict(settings.defaults)
    context.update({
        'select:Font': preview.Raw(next(value for title, value in settings.fonts if title == 'Asebi2')),
        'select:LineLength': '26rem', 'if:InkBleed': '0', 'if:Ink bleed': '0',
        'Title': '長雨', 'Name': 'nagame-theme', 'Description': DESCRIPTION,
        'MetaDescription': '長雨：縦組みの縦組みリンクの線と間隔を比較。',
        'Favicon': 'assets/avatar.svg', 'PortraitURL-96': 'assets/avatar.svg', 'AvatarShape': 'circle',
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
                 'Body': preview.Raw((fixtures / 'post.html').read_text()),
                 'PostID': '835051721798598656', 'PostType': 'text', 'TagsAsClasses': '',
                 'Permalink': 'https://nagame-theme.tumblr.com/post/835051721798598656',
                 'RelativePermalink': 'https://nagame-theme.tumblr.com/post/835051721798598656',
                 'DayOfMonth': '4', 'DayOfMonthWithZero': '04',
                 'ReplyCount': '0', 'ReblogCount': '0', 'LikeCount': '0', 'NoteCount': '0',
                 '_blocks': {'date': True, 'notreblog': True},
                 '_tags': [{'Tag': tag, 'TagURL': 'https://nagame-theme.tumblr.com/tagged/' + preview.quote(tag)} for tag in TAGS]})
    context['PostSummary'] = title
    context['_posts'] = [post]
    output.mkdir(parents=True, exist_ok=True)
    shutil.copytree(fixtures / 'assets', output / 'assets', dirs_exist_ok=True)
    shutil.copy2(ROOT / 'LICENSE.txt', output / 'LICENSE.txt')
    for style, (filename, label, description) in STYLES.items():
        document = preview.render(preview.parse(template), context)
        document = document.replace('<body', '<body data-link-style="' + style + '"', 1)
        document = document.replace('</head>', '<style>' + preview.NPF_DEFAULT_CSS + '</style><style>' + CSS + '</style></head>')
        links = ''.join('<a href="' + file + '"' + (' aria-current="page"' if key == style else '') + '>' + escape(name) + '</a>' for key, (file, name, _) in STYLES.items())
        controls = '<aside class="link-comparison shell"><h2>縦組みリンクの線と間隔</h2><nav aria-label="線と文字の間隔">' + links + '</nav><p>' + description + '</p><p>本文中の「Wikimedia Commons」「CC0 1.0」「青空文庫・作品カード」などで、欧文・和文の見え方を比較できます。</p></aside>'
        document = document.replace('<nav class="site-nav shell"', controls + '\n<nav class="site-nav shell"')
        document = document.replace('href="/"', 'href="https://nagame-theme.tumblr.com/"')
        document = document.replace('action="/search"', 'action="https://nagame-theme.tumblr.com/search"')
        document = document.replace('href="/archive"', 'href="https://nagame-theme.tumblr.com/archive"')
        document = re.sub(r'href="(/day/[^\"]*)"', r'href="https://nagame-theme.tumblr.com\1"', document)
        document = re.sub(r'<a class="post_media_photo_anchor" data-big-photo="([^"]+)"', r'<a class="post_media_photo_anchor" href="\1" target="_blank" data-big-photo="\1"', document)
        footer = '<p class="link-comparison-footer shell">公開デモと同じ本文・画像・書体を使ったローカル比較です。狭い間隔をテーマ本体へ適用し、前の間隔との比較用HTMLを用意しています。画像配置は採用済みの自動行取り20％です。素材と書体の出典・ライセンスはREADME.txtとassets内に収録しています。</p>'
        document = document.replace('</body>', footer + '</body>')
        (output / filename).write_text(document)
        print(output / filename)
    credits = (ROOT / 'tools/fixtures/figure-auto/README.txt').read_text().split('題材・書体と権利', 1)[1].split('再生成（', 1)[0]
    (output / 'README.txt').write_text('長雨：縦組みリンクの線と間隔の比較\n\nindex.html（狭い間隔0.06em）／previous.html（前の間隔0.2em）\nフォルダー内のHTMLとassetsを一緒に保管してください。両案とも縦組み全体で左側の線を使い、追加の離し量だけを比較します。\n\n題材・書体と権利' + credits)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'preview/link-spacing')
    build(parser.parse_args().output_dir)

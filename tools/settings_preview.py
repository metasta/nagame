#!/usr/bin/env python3
"""Render a compact settings matrix using the actual theme and existing posts."""

from __future__ import annotations

import argparse
from copy import deepcopy
from html import escape
import importlib.util
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parent.parent
POST_IDS = ('1', '2', '4', '5', '13', '33', '36')
CSS = '''
.settings-panel { margin:1rem auto; padding:.75rem 0; border-bottom:1px solid var(--rule); color:var(--muted); font:13px/1.7 var(--font-ui); writing-mode:horizontal-tb; text-align:start; }
.settings-panel h1,.settings-panel h2 { margin:0 0 .35rem; color:var(--ink); font:600 16px/1.6 var(--font-ui); }
.settings-panel p { margin:.35rem 0; }
.settings-panel nav { display:flex; flex-wrap:wrap; gap:.3rem; margin:.5rem 0; }
.settings-panel nav a,.settings-panel nav span { padding:.15rem .4rem; border:1px solid var(--rule); border-radius:3px; color:inherit; text-decoration:none; }
.settings-panel nav [aria-current] { color:var(--ink); border-color:currentColor; background:color-mix(in srgb,var(--ink) 5%,var(--paper)); }
.settings-guide { width:min(100% - 2rem,60rem); margin:2rem auto; }
.settings-guide ol { padding-left:1.5rem; }
.settings-guide li { margin:.75rem 0; }
.settings-guide small { display:block; color:var(--muted); }
@media print { .settings-panel { display:none; } }
'''


def cases() -> list[dict]:
    base = dict(font='Asebi2', line_length='26rem', ink_bleed=False, color_mode='light',
                show_title=True, show_description=True, show_avatar=True, avatar_shape='circle', colors={}, custom_css='')
    values = [
        ('system-light', '端末の明朝体', dict(font='System')),
        ('seiji-light', '青磁', dict(font='Seiji')),
        ('asebi-light', '馬酔木明朝2', {}),
        ('system-gothic-light', '端末のゴシック体', dict(font='SystemGothic')),
        ('seiji-gothic-light', '青磁ゴシック', dict(font='SeijiGothic')),
        ('square-avatar', '四角いプロフィール画像', dict(avatar_shape='square')),
        ('square-avatar-hidden', '四角・ヘッダー画像なし', dict(avatar_shape='square', show_avatar=False)),
        ('long-lines', '行長44', dict(line_length='44rem')),
        ('ink-bleed', 'にじみON', dict(ink_bleed=True)),
        ('dark', '暗色', dict(color_mode='dark')),
        ('no-title-custom-light', '題名なし・明色の変更', dict(show_title=False,
            colors={'Background':'#f1ede3', 'Text':'#30382f', 'Link':'#785330'})),
        ('no-description-custom-dark', '説明なし・暗色の変更', dict(show_description=False, color_mode='dark',
            colors={'Dark background':'#18232b', 'Dark text':'#e2e3da', 'Dark link':'#d7b57a'})),
        ('no-avatar-auto', 'アイコンなし・配色自動', dict(show_avatar=False, color_mode='auto')),
        ('all-hidden-custom-css', 'ヘッダー全非表示・CustomCSS', dict(show_title=False, show_description=False,
            show_avatar=False, color_mode='dark',
            custom_css='.answer-question-text { border-radius: 8px; border-style: dashed; }\n')),
    ]
    return [dict(base, **{'id': name, 'page': name + '.html', 'label': label}, **overrides)
            for name, label, overrides in values]


def summary(case: dict) -> str:
    hidden = [label for key, label in [('show_title','題名'),('show_description','説明'),('show_avatar','アイコン')]
              if not case[key]]
    text = f"{case['font']}／行長{case['line_length'].removesuffix('rem')}／にじみ{'ON' if case['ink_bleed'] else 'OFF'}／配色{case['color_mode']}"
    if hidden:
        text += '／非表示：' + '・'.join(hidden)
    text += '／画像の形：' + ('丸' if case['avatar_shape'] == 'circle' else '四角')
    if case['colors']:
        text += '／色：' + '、'.join(key + '=' + value for key, value in case['colors'].items())
    if case['custom_css']:
        text += '／CustomCSS：質問枠を破線・角丸8pxに変更'
    return text


def load_preview(source_root: Path):
    path = source_root / 'tools/preview.py'
    spec = importlib.util.spec_from_file_location('nagame_settings_preview_runtime', path)
    module = importlib.util.module_from_spec(spec)
    # Dataclass annotation resolution looks up its defining module.
    import sys
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def panel(case: dict, all_cases: list[dict]) -> str:
    links = ['<a href="index.html">案内</a>']
    for item in all_cases:
        if item['id'] == case['id']:
            links.append('<span aria-current="page">' + escape(item['label']) + '</span>')
        else:
            links.append('<a href="' + item['page'] + '">' + escape(item['label']) + '</a>')
    return ('<aside class="settings-panel shell"><h2>設定の表示見本：' + escape(case['label']) + '</h2>'
            '<p>' + escape(summary(case)) + '</p><nav aria-label="設定の見本">' + ''.join(links) + '</nav>'
            '<p>同じ7投稿を表示します。配色の操作は見本専用で、開き直すとこの初期設定に戻ります。</p></aside>')


def guide(all_cases: list[dict], defaults: dict) -> str:
    colors = {key: str(defaults['color:' + key]) for key in
              ('Background','Text','Link','Dark background','Dark text','Dark link')}
    palette = (':root{--paper:' + colors['Background'] + ';--ink:' + colors['Text']
        + ';--link:' + colors['Link'] + ';--font-ui:system-ui,-apple-system,"Yu Gothic",sans-serif;'
        '--muted:color-mix(in srgb,var(--ink) 66%,var(--paper));--rule:color-mix(in srgb,var(--ink) 18%,var(--paper));color-scheme:light}'
        '@media(prefers-color-scheme:dark){:root{--paper:' + colors['Dark background'] + ';--ink:'
        + colors['Dark text'] + ';--link:' + colors['Dark link'] + ';color-scheme:dark}}'
        'body{margin:0;background:var(--paper);color:var(--ink);font:14px/1.8 var(--font-ui)}a{color:var(--link)}')
    entries = ''.join('<li><a href="' + case['page'] + '">' + escape(case['label'])
        + '</a><small>' + escape(summary(case)) + '</small></li>' for case in all_cases)
    return ('<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" '
        'content="width=device-width,initial-scale=1"><title>長雨：設定の表示見本</title><style>' + palette + CSS
        + '</style></head><body><main class="settings-guide"><h1>長雨：設定の表示見本</h1>'
        f'<p>書体・行長・にじみ・配色・ヘッダー表示・CustomCSSを{len(all_cases)}条件で見比べます。'
        '各ページには、同じ既存サンプル7投稿を実テーマで表示します。</p><ol>' + entries
        + '</ol><p>本文、長文、画像と文章、写真、質問への回答、投票、音声を含みます。'
        '自動配色はOS設定に従います。Webフォントは本体の配信元を参照します。</p>'
        '<p>この生成では公開テーマ・投稿を変更しません。JavaScript無効の検証は含みません。</p>'
        '<p><a href="cases.json">各ページの設定（JSON）</a></p></main></body></html>')


def build(source_root: Path, output_dir: Path) -> None:
    source_root = source_root.resolve()
    output_dir = output_dir.resolve()
    runtime = load_preview(source_root)
    template = (source_root / 'nagame-theme.html').read_text(encoding='utf-8')
    settings = runtime.MetaSettings()
    settings.feed(template)
    stacks = runtime.font_stacks(settings)
    posts = {post['PostID']: post for post in runtime.fixtures()}
    selected = [deepcopy(posts[number]) for number in POST_IDS]
    all_cases = cases()
    nodes = runtime.parse(template)
    output_dir.mkdir(parents=True, exist_ok=True)
    for case in all_cases:
        context = dict(settings.defaults)
        for key in list(context):
            if key.startswith('if:') and runtime.normalized(key[3:]) == 'inkbleed':
                context[key] = '1' if case['ink_bleed'] else '0'
        context.update({
            'select:Font': runtime.Raw(stacks[case['font']]), 'select:LineLength': case['line_length'],
            'select:Color mode': case['color_mode'], 'if:InkBleed': '1' if case['ink_bleed'] else '0',
            'Title':'長雨', 'Name':runtime.BLOG_NAME, 'Description':runtime.BLOG_DESCRIPTION,
            'MetaDescription':'長雨の設定による表示の違いを確認するローカル見本。',
            'Favicon':runtime.graphic(), 'PortraitURL-64':runtime.graphic(width=64,height=64),
            'PortraitURL-96':runtime.graphic(width=96,height=96), 'AvatarShape':case['avatar_shape'],
            'AskerPortraitURL-64':runtime.graphic('#c9bca8',64,64),
            'AnswererPortraitURL-64':runtime.graphic(width=64,height=64),
            'RSS':'#rss', 'BlogURL':'index.html', 'BlogLanguage':'ja', 'CopyrightYears':'2014–2026',
            'CustomCSS':runtime.Raw(case['custom_css']), 'SearchQuery':'', '_posts':selected, '_pages':[],
            '_blocks':{'showtitle':case['show_title'], 'showdescription':case['show_description'],
                'showavatar':case['show_avatar'], 'indexpage':True, 'permalinkpage':False,
                'pagination':False, 'permalinkpagination':False, 'daypagination':False, 'daypage':False,
                'postsummary':False, 'searchpage':False, 'nosearchresults':False, 'tagpage':False,
                'haspages':False, 'askenabled':False, 'submissionsenabled':False},
        })
        for key, value in case['colors'].items():
            context['color:' + key] = value
        page = runtime.render(nodes, context)
        remaining = runtime.BLOCK.search(page) or runtime.VARIABLE.search(page)
        if remaining:
            raise ValueError('Unexpanded theme token in ' + case['page'] + ': ' + remaining[0])
        # Isolate preview interactions from the published theme and other cases.
        storage_key = 'nagame-settings-preview-' + case['id']
        page = page.replace('nagame-color-mode', storage_key)
        reset = ('<script>try{localStorage.removeItem(' + json.dumps(storage_key)
                 + ')}catch(_){}</script>\n')
        page = page.replace('<script>', reset + '<script>', 1)
        page = page.replace('</head>', '<style>' + runtime.NPF_DEFAULT_CSS + '</style><style>' + CSS + '</style></head>', 1)
        page = page.replace('<nav class="site-nav shell"', panel(case, all_cases) + '<nav class="site-nav shell"', 1)
        page = page.replace('<body', '<body data-settings-case="' + case['id'] + '"', 1)
        found = re.findall(r'<article\b[^>]*\bid="post-([^" ]+)"', page)
        if found != list(POST_IDS) or str(selected[0]['Body']) not in page:
            raise ValueError('Expected seven existing post bodies in ' + case['page'])
        header = page.split('<header class="site-header">', 1)[1].split('</header>', 1)[0]
        for key, marker in [('show_title','site-title'), ('show_description','site-description'), ('show_avatar','class="avatar ')]:
            if (marker in header) != case[key]:
                raise ValueError('Incorrect header visibility in ' + case['page'] + ': ' + key)
        (output_dir / case['page']).write_text(page, encoding='utf-8')
    (output_dir / 'index.html').write_text(guide(all_cases, settings.defaults), encoding='utf-8')
    manifest = {'source_root':str(source_root), 'theme':'nagame-theme.html', 'post_ids':list(POST_IDS),
                'case_count':len(all_cases), 'storage':'Case-specific preview keys reset on each page load.',
                'cases':all_cases}
    (output_dir / 'cases.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'PASS: {len(all_cases)} setting pages + index; seven original posts each; no unexpanded tokens; header visibility matches')
    print(output_dir / 'index.html')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, default=ROOT)
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'preview/settings')
    args = parser.parse_args()
    build(args.source_root, args.output_dir)


if __name__ == '__main__':
    main()

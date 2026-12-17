#!/usr/bin/env python3
"""Preview a small explicit Aozora-ruby notation subset through the current theme.

No production source or Tumblr post is changed. The compiled current theme
performs conversion exactly once; the preview script audits its result.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from html import escape
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / 'fixtures' / 'aozora-ruby'
PAGES = {'System': 'system.html', 'Seiji': 'seiji.html',
         'SystemGothic': 'system-gothic.html', 'SeijiGothic': 'seiji-gothic.html'}


def load_runtime(source_root: Path):
    spec = importlib.util.spec_from_file_location('nagame_aozora_ruby_runtime', source_root / 'tools/preview.py')
    runtime = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = runtime
    spec.loader.exec_module(runtime)
    return runtime


def introduction(runtime, selected: str) -> str:
    links = []
    for font, filename in PAGES.items():
        label = escape(runtime.FONT_LABELS[font])
        links.append('<span aria-current="page">' + label + '</span>' if font == selected else
                     '<a href="' + filename + '">' + label + '</a>')
    return ('<aside class="aozora-intro shell"><h1>長雨：明示型ルビ記法の表示確認</h1>'
            '<p>本文に<code>｜親文字《よみ》</code>と記し、表示時にルビへ変換します。'
            '対象は青空文庫形式の一部だけです。全仕様には対応しません。この見本は本体の処理を検証します。</p>'
            '<p>入力と結果を交互に示します。書式の見本は架空の短文です。文学作品の引用ではありません。</p>'
            '<p>Tumblrの標準画面・アプリ・別テーマでは、記号を含む原稿のまま表示します。JavaScript無効の環境も同じです。</p>'
            '<p>同じテキストノード内で完結する指定だけを変換します。記法に不備がある段落は、そのまま保ちます。</p>'
            '<nav aria-label="書体の比較">' + ''.join(links) + '</nav>'
            '<p id="aozora-status" role="status" aria-live="polite">検査を準備します。</p>'
            '<p><a href="cases.json">比較条件</a> · <a href="README.txt">対応する記法</a></p></aside>')


def build(source_root: Path, output_dir: Path, selected_font: str = 'Seiji') -> None:
    runtime = load_runtime(source_root)
    template = (source_root / 'nagame-theme.html').read_text(encoding='utf-8')
    settings = runtime.MetaSettings()
    settings.feed(template)
    stacks = runtime.font_stacks(settings)
    cases = json.loads((FIXTURES / 'cases.json').read_text(encoding='utf-8'))
    assert len({case['id'] for case in cases}) == len(cases)
    posts = []
    for case in cases:
        post = deepcopy(runtime.fixtures()[0])
        identifier = 'aozora-' + case['id']
        post.update({'Title': '結果：' + case['title'], 'PostTitle': '結果：' + case['title'],
                     'Body': runtime.Raw('<div class="aozora-output" id="' + identifier + '">' + case['html'] + '</div>'),
                     'PostID': identifier, 'Permalink': '#post-' + identifier, 'RelativePermalink': '#post-' + identifier,
                     'ReblogURL': '#post-' + identifier, 'TagsAsClasses': '', 'ReplyCount': '0', 'ReblogCount': '0',
                     'LikeCount': '0', 'NoteCount': '0', 'NoteCountWithLabel': '0', '_tags': [], '_reblogs': []})
        posts.append(post)
    output_dir.mkdir(parents=True, exist_ok=True)
    for filename in ('preview.js', 'style.css', 'README.txt', 'cases.json'):
        shutil.copyfile(FIXTURES / filename, output_dir / filename)
    nodes = runtime.parse(template)
    for font, filename in PAGES.items():
        context = dict(settings.defaults)
        context.update({'select:Font': runtime.Raw(stacks[font]), 'select:LineLength': '26rem',
                        'select:Color mode': 'auto', 'if:InkBleed': '0', 'if:Ink bleed': '0',
                        'Title': '長雨', 'Name': runtime.BLOG_NAME,
                        'Description': runtime.Raw('<p>本文のルビ記法を試すための、ローカル見本です。</p>'),
                        'MetaDescription': '明示型ルビ記法の試作。', 'Favicon': runtime.graphic(),
                        'PortraitURL-64': runtime.graphic(width=64, height=64),
                        'PortraitURL-96': runtime.graphic(width=96, height=96),
                        'AvatarShape': 'circle', 'RSS': '#rss', 'BlogURL': 'index.html', 'BlogLanguage': 'ja',
                        'CopyrightYears': '2014–2026', 'CustomCSS': runtime.Raw(''), 'SearchQuery': '',
                        '_posts': posts, '_pages': [], '_blocks': {'showtitle': True, 'showdescription': True,
                            'showavatar': True, 'indexpage': True, 'permalinkpage': False, 'pagination': False,
                            'permalinkpagination': False, 'daypagination': False, 'daypage': False,
                            'postsummary': False, 'searchpage': False, 'nosearchresults': False,
                            'tagpage': False, 'haspages': False, 'askenabled': False, 'submissionsenabled': False}})
        page = runtime.render(nodes, context)
        if runtime.BLOCK.search(page) or runtime.VARIABLE.search(page):
            raise ValueError('Unexpanded theme token')
        for number, case in enumerate(cases, 1):
            marker = '<article id="post-aozora-' + case['id'] + '"'
            if page.count(marker) != 1:
                raise ValueError('Missing or duplicated case: ' + case['id'])
            panel = ('<section class="aozora-input" aria-labelledby="input-' + case['id'] + '">'
                     '<h2 id="input-' + case['id'] + '">入力 ' + str(number) + '：' + escape(case['title']) + '</h2>'
                     '<pre><code>' + escape(case['html']) + '</code></pre><p>' + escape(case['note']) + '</p></section>')
            page = page.replace(marker, panel + marker, 1)
        encoded = json.dumps(cases, ensure_ascii=True, separators=(',', ':')).replace('<', chr(92) + 'u003c')
        assert json.loads(encoded) == cases, 'Case metadata JSON did not round-trip'
        boot = ('<script type="application/json" id="aozora-cases">' + encoded + '</script>'
                '<script src="preview.js"></script>')
        page = page.replace('</main>', '</main>' + boot, 1)
        page = page.replace('</head>', '<link rel="stylesheet" href="style.css"></head>', 1)
        page = page.replace('<nav class="site-nav shell"', introduction(runtime, font) + '<nav class="site-nav shell"', 1)
        # Local preview preferences must not inherit the public demo's state.
        page = page.replace('nagame-color-mode', 'nagame-aozora-ruby-preview-' + font)
        (output_dir / filename).write_text(page, encoding='utf-8')
        if font == selected_font:
            (output_dir / 'index.html').write_text(page, encoding='utf-8')
    manifest = {'theme': 'nagame-theme.html', 'theme_version': re.search(r'nagame v([^\s]+)', template)[1],
                'pages': PAGES, 'default_font': selected_font, 'case_count': len(cases),
                'expected_new_ruby': sum(case['converted'] for case in cases),
                'generator_modifies_production_source': False, 'tumblr_posts_changed': False,
                'syntax': 'explicit U+FF5C base U+300A reading U+300B only',
                'scope': 'p; complete notation in a single eligible text node; invalid paragraph unchanged',
                'runtime': 'DOM DocumentFragment; no HTML parsing or source-node cloning',
                'before_initial_theme_layout': True, 'auto_detect_kanji_base': False,
                'all_aozora_annotations_supported': False, 'production_adoption_decided': True,
                'converter_source': 'src/typesetting.js via compiled nagame-theme.html',
                'independent_preview_converter': False, 'idempotence_test': 'Node extracts actual production functions'}
    (output_dir / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'PASS: {len(cases)} cases, four font pages and selected index; standalone preview only')
    print(output_dir / 'index.html')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, default=ROOT)
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'preview/aozora-ruby')
    parser.add_argument('--font', choices=tuple(PAGES), default='Seiji')
    args = parser.parse_args()
    build(args.source_root.resolve(), args.output_dir.resolve(), args.font)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Compare automatic inter-script spacing through the actual Nagame theme.

The preview is local only. Its native select changes a CSS property and asks
Nagame to recalculate the existing flow; it never rewrites the sample text.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from html import escape
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
PAGES = {
    'System': 'system.html',
    'Seiji': 'seiji.html',
    'Asebi2': 'asebi.html',
    'SystemGothic': 'system-gothic.html',
    'SeijiGothic': 'seiji-gothic.html',
}
SCOPE = '.typeset, .site-title, .post-date, .tags'
CSS = '''
:root { --preview-autospace: normal; }
.typeset, .site-title, .post-date, .tags { text-autospace: var(--preview-autospace); }
.typeset rt, .typeset code, .typeset kbd, .typeset samp, pre { text-autospace: no-autospace; }
.autospace-audit { margin:1rem auto; padding:.75rem 0; border-bottom:1px solid var(--rule); color:var(--muted); font:13px/1.7 var(--font-ui); writing-mode:horizontal-tb; }
.autospace-audit h1 { margin:0 0 .4rem; color:var(--ink); font:600 16px/1.6 var(--font-ui); }
.autospace-audit p { margin:.35rem 0; }
.autospace-audit label { display:block; margin:.5rem 0; }
.autospace-audit select { margin-inline-start:.5rem; padding:.2rem; font:inherit; color:var(--ink); background:var(--paper); }
.autospace-audit nav { display:flex; flex-wrap:wrap; gap:.35rem; margin:.5rem 0; }
.autospace-audit nav a, .autospace-audit nav span { padding:.15rem .5rem; border:1px solid var(--rule); border-radius:3px; color:inherit; text-decoration:none; }
.autospace-audit nav [aria-current] { border-color:var(--ink); color:var(--ink); }
.typeset [data-autospace-case]:not([data-autospace-case="long"]) { text-align:start; text-align-last:start; }
.probe-boundary { outline:1px solid color-mix(in srgb,var(--link) 24%,transparent); }
.autospace-label { font-weight:400; }
@media print { .autospace-audit { display:none; } }
'''
SCRIPT = '''<script>
(() => {
  'use strict';
  const control = document.getElementById('autospace-select');
  const status = document.getElementById('autospace-status');
  const query = new URLSearchParams(location.search).get('space');
  if (query === 'normal' || query === 'no-autospace') control.value = query;
  function apply() {
    document.documentElement.style.setProperty('--preview-autospace', control.value);
    document.documentElement.dataset.autospaceMode = control.value;
    const supported = CSS.supports('text-autospace', control.value);
    status.textContent = supported ? '指定を認識しています。見本の空きと改段を比較してください。'
      : 'このブラウザは指定に未対応です。切替前後の表示は変わりません。';
    status.dataset.supported = supported ? 'true' : 'false';
    requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
  }
  control.addEventListener('change', apply);
  apply();
})();
</script>'''


def load_runtime(source_root: Path):
    spec = importlib.util.spec_from_file_location('nagame_autospace_preview_runtime', source_root / 'tools/preview.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def samples(runtime) -> tuple[list[dict], str]:
    long_text = '和文ABC和文、第12巻と2026年、文字列A1の前後を確認。' * 36
    cases = [
        ('alpha', '欧文の境界', '<span id="alpha-before" class="probe-boundary">漢</span><span id="alpha-latin" class="probe-boundary">ABC</span><span id="alpha-after" class="probe-boundary">字</span>。和文Tumblr和文。'),
        ('numeric', '数字の境界', '<span id="numeric-before" class="probe-boundary">第</span><span id="numeric-digits" class="probe-boundary">12</span><span id="numeric-after" class="probe-boundary">巻</span>。和文2026和文。'),
        ('spaces', '入力済みの空白', '<span id="space-before" class="probe-boundary">漢</span> <span id="space-latin" class="probe-boundary">ABC</span> <span id="space-after" class="probe-boundary">字</span>。第 12 巻。'),
        ('links', 'リンクの境界', '<span id="link-before" class="probe-boundary">漢</span><a id="link-latin" class="probe-boundary" href="https://example.com/ABC">ABC</a><span id="link-after" class="probe-boundary">字</span>。<a href="https://example.com/">和文ABC和文</a>。'),
        ('ruby', 'ルビの境界', '漢<ruby id="ruby-base">ABC<rt>エービーシー</rt></ruby>字。<ruby>第12巻<rt>だい12かんABC</rt></ruby>。'),
        ('orientation', '正立と縦中横', '第<span id="upright-one" class="upright probe-boundary">3</span>巻、第<span id="tcy-two" class="tcy probe-boundary">12</span>巻、第<span id="sideways-three" class="probe-boundary">123</span>巻。10kgとCSS3。'),
        ('url-code', 'URLとコード', 'URL：<a id="ascii-url" href="https://example.com/type/ABC123">https://example.com/type/ABC123</a>。コード：<code id="code-sample">const 名称 = "ABC";</code>。'),
        ('japanese', '和文のみ', '<span id="jp-before" class="probe-boundary">漢</span><span id="jp-after" class="probe-boundary">字</span>。雨の日の読書と日本語の縦書き。'),
        ('long', '改段の確認', long_text),
        ('caption', '短い横組の説明', '<span id="caption-before" class="probe-boundary">漢</span><span id="caption-latin" class="probe-boundary">ABC</span><span id="caption-after" class="probe-boundary">字</span>。第12巻。'),
    ]
    result = []
    body = []
    for name, label, content in cases:
        inner = '<span class="autospace-label">' + escape(label) + '：</span>' + content
        if name == 'caption':
            figure = '<figure class="tmblr-full"><img src="' + runtime.graphic(width=400, height=120) + '" width="400" height="120" alt="短い説明文の比較用図形">'
            body.append(figure + '<figcaption id="case-caption" data-autospace-case="caption">' + inner + '</figcaption></figure>')
        else:
            body.append('<p id="case-' + name + '" data-autospace-case="' + name + '">' + inner + '</p>')
        result.append({'id': name, 'label': label, 'text': runtime.plain(inner)})
    return result, ''.join(body)


def controls(runtime, font: str) -> str:
    links = []
    for name, filename in PAGES.items():
        label = escape(runtime.FONT_LABELS[name])
        links.append('<span aria-current="page">' + label + '</span>' if name == font else '<a href="' + filename + '">' + label + '</a>')
    return ('<aside class="autospace-audit shell"><h1>長雨：和欧文間の空き</h1>'
        '<label for="autospace-select">和欧文間の空き<select id="autospace-select">'
        '<option value="normal">自動で空ける</option><option value="no-autospace">空けない（比較用）</option></select></label>'
        '<nav aria-label="書体の比較">' + ''.join(links) + '</nav>'
        '<p><output id="autospace-status" aria-live="polite"></output></p>'
        '<p>同じ文字列を実テーマで表示します。薄い枠は計測用の文字の範囲です。'
        '入力済みの空白、リンク、ルビ、正立・縦中横、複段と短い横組キャプションを比較できます。</p>'
        '<p>横組キャプションは変更しない対照例です。本文の空きはCSSだけで切り替え、文字列は書き換えません。'
        '公開テーマ・投稿は変更しません。<a href="cases.json">比較条件</a></p></aside>')


def build(source_root: Path, output_dir: Path, selected_font: str = 'Seiji') -> None:
    runtime = load_runtime(source_root)
    template = (source_root / 'nagame-theme.html').read_text(encoding='utf-8')
    settings = runtime.MetaSettings()
    settings.feed(template)
    stacks = runtime.font_stacks(settings)
    sample_cases, body = samples(runtime)
    post = deepcopy(runtime.fixtures()[0])
    post.update({'Title': '和欧文ABC12の空き', 'Body': runtime.Raw(body), 'PostID': 'autospace',
        'Permalink': '#post-autospace', 'TagsAsClasses': '',
        '_tags': [{'Tag': tag, 'TagURL': '#tag-' + str(i)} for i, tag in enumerate(['和文ABC和文', '大正3年', '昭和19年', 'CSS3', '10kg'], 1)]})
    output_dir.mkdir(parents=True, exist_ok=True)
    nodes = runtime.parse(template)
    for font, filename in PAGES.items():
        context = dict(settings.defaults)
        for key in list(context):
            if key.startswith('if:') and runtime.normalized(key[3:]) == 'inkbleed':
                context[key] = '0'
        context.update({'select:Font':runtime.Raw(stacks[font]), 'select:LineLength':'26rem',
            'select:Color mode':'light', 'if:InkBleed':'0', 'Title':'長雨', 'Name':runtime.BLOG_NAME,
            'Description':runtime.Raw('<p>和文ABC和文。第12巻の表示比較。</p>'),
            'MetaDescription':'長雨の和欧文間隔を比較する見本。', 'Favicon':runtime.graphic(),
            'PortraitURL-64':runtime.graphic(width=64,height=64), 'PortraitURL-96':runtime.graphic(width=96,height=96),
            'AvatarShape':'circle', 'RSS':'#rss', 'BlogURL':'index.html', 'BlogLanguage':'ja',
            'CopyrightYears':'2014–2026', 'CustomCSS':runtime.Raw(''), 'SearchQuery':'',
            '_posts':[post], '_pages':[], '_blocks':{'showtitle':True,'showdescription':True,
                'showavatar':True,'indexpage':True,'permalinkpage':False,'pagination':False,
                'permalinkpagination':False,'daypagination':False,'daypage':False,'postsummary':False,
                'searchpage':False,'nosearchresults':False,'tagpage':False,'haspages':False,
                'askenabled':False,'submissionsenabled':False}})
        page = runtime.render(nodes, context)
        if runtime.BLOCK.search(page) or runtime.VARIABLE.search(page):
            raise ValueError('Unexpanded theme token in ' + filename)
        for case in sample_cases:
            if page.count('data-autospace-case="' + case['id'] + '"') != 1:
                raise ValueError('Sample missing or duplicated: ' + case['id'])
        page = page.replace('nagame-color-mode', 'nagame-autospace-preview-' + font)
        reset = '<script>try{localStorage.removeItem(' + json.dumps('nagame-autospace-preview-' + font) + ')}catch(_){}</script>'
        page = page.replace('<script>', reset + '<script>', 1)
        page = page.replace('</head>', '<style>' + runtime.NPF_DEFAULT_CSS + '</style><style>' + CSS + '</style></head>', 1)
        page = page.replace('<nav class="site-nav shell"', controls(runtime, font) + '<nav class="site-nav shell"', 1)
        page = page.replace('</body>', SCRIPT + '</body>')
        page = page.replace('<body ', '<body data-autospace-font="' + font + '" ', 1)
        (output_dir / filename).write_text(page, encoding='utf-8')
        if font == selected_font:
            (output_dir / 'index.html').write_text(page, encoding='utf-8')
    manifest = {'theme':'nagame-theme.html','default_font':selected_font,'pages':PAGES,
        'modes':['normal','no-autospace'],'scope':SCOPE,'excluded':['rt','code','kbd','samp','pre'],
        'cases':sample_cases,'post_id':'autospace','source_characters_unchanged':True}
    (output_dir / 'cases.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('PASS: five font pages + selected index; ten cases each; source text retained; no unexpanded tokens')
    print(output_dir / 'index.html')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, default=ROOT)
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'preview/autospace')
    parser.add_argument('--font', choices=tuple(PAGES), default='Seiji', help='Font shown by index.html; all five font pages are generated.')
    args = parser.parse_args()
    build(args.source_root.resolve(), args.output_dir.resolve(), args.font)


if __name__ == '__main__':
    main()

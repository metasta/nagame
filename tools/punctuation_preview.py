#!/usr/bin/env python3
"""Compare punctuation spacing through the actual Nagame theme.

The mode is selected in the head before the first typesetting measurement.
Changing it reloads the page; the sample text and markup stay unchanged.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from html import escape
import hashlib
import json
from pathlib import Path

from autospace_preview import PAGES, load_runtime

ROOT = Path(__file__).resolve().parent.parent
MODES = ('normal', 'trim-start', 'space-first', 'space-all')
SCOPE = '.typeset'
CSS = '''
/* Match only an accepted value. A browser that rejects it gets no new rule. */
@supports (text-spacing-trim: normal) {
  html[data-punctuation-supported="true"][data-punctuation-mode="normal"] .typeset { text-spacing-trim: normal; }
  html[data-punctuation-supported="true"][data-punctuation-mode="trim-start"] .typeset { text-spacing-trim: trim-start; }
  html[data-punctuation-supported="true"][data-punctuation-mode="space-first"] .typeset { text-spacing-trim: space-first; }
  html[data-punctuation-supported="true"][data-punctuation-mode="space-all"] .typeset { text-spacing-trim: space-all; }
  html[data-punctuation-supported="true"] .typeset :is(rt, code, kbd, samp),
  html[data-punctuation-supported="true"] pre { text-spacing-trim: space-all; }
}
.punctuation-audit { margin:1rem auto; padding:.75rem 0; border-bottom:1px solid var(--rule); color:var(--muted); font:13px/1.7 var(--font-ui); writing-mode:horizontal-tb; }
.punctuation-audit h1 { margin:0 0 .4rem; color:var(--ink); font:600 16px/1.6 var(--font-ui); }
.punctuation-audit p { margin:.35rem 0; }
.punctuation-audit label { display:block; margin:.5rem 0; }
.punctuation-audit select { margin-inline-start:.5rem; padding:.2rem; font:inherit; color:var(--ink); background:var(--paper); }
.punctuation-audit nav { display:flex; flex-wrap:wrap; gap:.35rem; margin:.5rem 0; }
.punctuation-audit nav a, .punctuation-audit nav span { padding:.15rem .5rem; border:1px solid var(--rule); border-radius:3px; color:inherit; text-decoration:none; }
.punctuation-audit nav [aria-current] { border-color:var(--ink); color:var(--ink); }
.typeset [data-punctuation-case]:not([data-punctuation-case="long"]) { text-align:start; text-align-last:start; }
.punctuation-probe { outline:1px solid color-mix(in srgb,var(--link) 24%,transparent); }
@media print { .punctuation-audit { display:none; } }
'''
HEAD_SCRIPT = '''<script>
(() => {
  const modes = ['normal', 'trim-start', 'space-first', 'space-all'];
  const requested = new URLSearchParams(location.search).get('trim');
  const mode = modes.includes(requested) ? requested : 'normal';
  document.documentElement.dataset.punctuationMode = mode;
  document.documentElement.dataset.punctuationSupported =
    typeof CSS !== 'undefined' && CSS.supports('text-spacing-trim', mode) ? 'true' : 'false';
})();
</script>'''
SCRIPT = '''<script>
(() => {
  'use strict';
  const control = document.getElementById('punctuation-select');
  const status = document.getElementById('punctuation-status');
  const mode = document.documentElement.dataset.punctuationMode;
  const supported = document.documentElement.dataset.punctuationSupported === 'true';
  control.value = mode;
  status.textContent = supported ? '指定を認識しています。実際に詰まるかは書体にも依存するため、行頭・約物の連続・行末を比較してください。'
    : 'このブラウザは選択した指定に未対応です。新しい約物詰めのルールを適用せず、従来の表示を保ちます。';
  status.dataset.supported = supported ? 'true' : 'false';
  document.querySelectorAll('.punctuation-audit nav a').forEach(link => {
    const url = new URL(link.getAttribute('href'), location.href);
    url.searchParams.set('trim', mode);
    link.href = url.href;
  });
  control.addEventListener('change', () => {
    const url = new URL(location.href);
    url.searchParams.set('trim', control.value);
    location.assign(url.href);
  });
})();
</script>'''
SCRIPT = SCRIPT.encode('ascii', 'backslashreplace').decode('ascii')


def samples(runtime) -> tuple[list[dict], str]:
    # Ordinary text nodes are kept intact; only the dedicated measurement case
    # adds inline spans, so span boundaries cannot influence every example.
    automatic = '「雨の庭」では、（苔と石）、『茶の本』を読む。' * 12
    long_text = '「雨の日」の庭を眺める。（苔、石、木々）。『茶の本』には、「『空き家』という考え」が記される。' * 28
    cases = [
        ('open-first', '段落の先頭', '「雨の庭」を読む。'),
        ('open-paren', '丸括弧で始まる段落', '（雨の庭）を眺める。'),
        ('open-double', '二重かぎ括弧で始まる段落', '『茶の本』を読む。'),
        ('open-square', '隅付き括弧で始まる段落', '【庭の記録】雨の朝。'),
        ('open-wrap', '自動改行の前後', automatic),
        ('open-br', '明示改行の後', '最初の行。<br>「雨の庭」を読む。<br>（苔と石）を眺める。<br>『茶の本』と【庭の記録】。'),
        ('consecutive', '閉じ括弧と開き括弧の連続', '【（「庭」）】「雨」『茶』。（庭）「雨」。'),
        ('punctuation', '句読点の前後', '文、文。文、「庭」。文（苔、石）。'),
        ('nested', '開き括弧の連続', '「『雨の庭』を読む」。『「空き家」の考え』。'),
        ('links', 'リンクの境界', '文（<a id="punctuation-link" href="https://example.com/garden">雨の庭</a>）、「<a href="https://example.com/tea">茶の本</a>」。'),
        ('ruby', 'ルビを含む括弧', '「<ruby id="punctuation-ruby">数寄屋<rt id="punctuation-rt">すきや</rt></ruby>」と（<ruby>茶室<rt>ちゃしつ</rt></ruby>）。'),
        ('spaces', '入力済みの空白', '　「全角空白を一字」。 「半角空白を一字」。（庭）　「雨」。（庭） 「雨」。'),
        ('orientation', '正立数字・縦中横・横倒し英字', '第<span id="punctuation-upright" class="upright">3</span>巻、第<span id="punctuation-tcy" class="tcy">12</span>巻。（ABC）「CSS3」。'),
        ('code', 'コードを詰めない対照', '本文（庭）「雨」。<code id="punctuation-code">（庭）「雨」</code>。'),
        ('probes', '計測用のまとまり', '<span id="punctuation-open-probe" class="punctuation-probe">「庭」</span><span id="punctuation-next-probe" class="punctuation-probe">「雨」</span>。<span id="punctuation-pair-probe" class="punctuation-probe">（庭）「雨」</span>。'),
        ('long', '長文の改段', long_text),
        ('author-open', '入力済み全角空白の直後', '　「庭」を読む。'),
        ('two-indent', '原稿の二字下げ指定', '「庭」を読む。'),
        ('plain-metrics', '字下げなしの文字単位計測', '「庭」『雨』。（茶）「石」。'),
    ]
    result, body = [], []
    for name, label, content in cases:
        # Range measurements can use the existing p ID and text-node offsets.
        # Keep ordinary punctuation in one Text node instead of wrapping glyphs.
        attrs = ' style="text-indent:2em"' if name == 'two-indent' else ' style="text-indent:0"' if name == 'plain-metrics' else ''
        body.append('<h3>' + escape(label) + '</h3><p id="case-' + name + '" data-punctuation-case="' + name + '"' + attrs + '>' + content + '</p>')
        result.append({'id':name, 'label':label, 'text':runtime.plain(content),
            'paragraph_indent':'authored 2em' if name == 'two-indent' else 'authored 0' if name == 'plain-metrics' else 'authored U+3000; no additional indent' if name in ['spaces', 'author-open'] else 'preserve explicit br' if name == 'open-br' else 'production paragraph classification'})
    return result, ''.join(body)


def controls(runtime, font: str) -> str:
    links = []
    for name, filename in PAGES.items():
        label = escape(runtime.FONT_LABELS[name])
        links.append('<span aria-current="page">' + label + '</span>' if name == font else '<a href="' + filename + '">' + label + '</a>')
    return ('<aside class="punctuation-audit shell"><h1>長雨：句読点と括弧の空き</h1>'
        '<label for="punctuation-select">約物の空き<select id="punctuation-select">'
        '<option value="normal">現行・ブラウザ標準（normal）</option>'
        '<option value="trim-start">すべての行頭を詰める（trim-start）</option>'
        '<option value="space-first">初行・明示改行後は保つ（space-first）</option>'
        '<option value="space-all">詰めない対照（space-all）</option></select></label>'
        '<nav aria-label="書体の比較">' + ''.join(links) + '</nav>'
        '<p><output id="punctuation-status" aria-live="polite"></output></p>'
        '<p>同じ文字列を実テーマで表示します。行頭・約物の連続・行末の空きを比較してください。'
        '短い見本は両端揃えを解除し、最後の長文は本文と同じ両端揃えで表示します。</p>'
        '<p>本文の指定だけを切り替えます。ルビの読みとコードは詰めない対照です。'
        '設定は最初の段組み前に適用し、切替時は同じページを読み直して組み直します。'
        '通常段落の一字下げ、入力済み全角空白、二字下げ、明示改行と自動折返しを含みます。'
        '薄い枠の計測例以外は、文字ごとのspanで分割していません。'
        '公開テーマ・投稿は変更しません。<a href="cases.json">比較条件</a></p></aside>')


def build(source_root: Path, output_dir: Path, selected_font: str = 'Seiji') -> None:
    runtime = load_runtime(source_root)
    template = (source_root / 'nagame-theme.html').read_text(encoding='utf-8')
    settings = runtime.MetaSettings()
    settings.feed(template)
    stacks = runtime.font_stacks(settings)
    sample_cases, body = samples(runtime)
    post = deepcopy(runtime.fixtures()[0])
    post.update({'Title':'句読点と括弧の空き', 'Body':runtime.Raw(body), 'PostID':'punctuation',
        'Permalink':'#post-punctuation', 'TagsAsClasses':'', '_tags':[]})
    output_dir.mkdir(parents=True, exist_ok=True)
    nodes = runtime.parse(template)
    for font, filename in PAGES.items():
        context = dict(settings.defaults)
        for key in list(context):
            if key.startswith('if:') and runtime.normalized(key[3:]) == 'inkbleed':
                context[key] = '0'
        context.update({'select:Font':runtime.Raw(stacks[font]), 'select:LineLength':'26rem',
            'select:Color mode':'light', 'if:InkBleed':'0', 'Title':'長雨', 'Name':runtime.BLOG_NAME,
            'Description':runtime.Raw('<p>句読点と括弧の空きを比較する見本。</p>'),
            'MetaDescription':'長雨の句読点と括弧の空きを比較する見本。', 'Favicon':runtime.graphic(),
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
            if page.count('data-punctuation-case="' + case['id'] + '"') != 1:
                raise ValueError('Sample missing or duplicated: ' + case['id'])
        storage_key = 'nagame-punctuation-preview-' + font
        page = page.replace('nagame-color-mode', storage_key)
        reset = '<script>try{localStorage.removeItem(' + json.dumps(storage_key) + ')}catch(_){}</script>'
        page = page.replace('<head>', '<head>' + HEAD_SCRIPT, 1).replace('<script>', reset + '<script>', 1)
        page = page.replace('</head>', '<style>' + runtime.NPF_DEFAULT_CSS + '</style><style>' + CSS + '</style></head>', 1)
        page = page.replace('<nav class="site-nav shell"', controls(runtime, font) + '<nav class="site-nav shell"', 1)
        page = page.replace('</body>', SCRIPT + '</body>')
        page = page.replace('<body ', '<body data-punctuation-font="' + font + '" ', 1)
        (output_dir / filename).write_text(page, encoding='utf-8')
        if font == selected_font:
            (output_dir / 'index.html').write_text(page, encoding='utf-8')
    manifest = {'theme':'nagame-theme.html','default_font':selected_font,'pages':PAGES,
        'modes':list(MODES),'scope':SCOPE,'excluded':['rt','code','kbd','samp','pre'],
        'cases':sample_cases,'post_id':'punctuation','source_characters_unchanged':True,
        'production_source_sha256':hashlib.sha256(template.encode('utf-8')).hexdigest(),
        'mode_switch':'query navigation; mode selected in head before initial layout',
        'unsupported':'no new text-spacing-trim rules match when selected value is unsupported',
        'ordinary_cases_keep_original_text_nodes':True,
        'baseline_case_ids':[case['id'] for case in sample_cases[:16]],
        'range_probes':[
            {'id':'case-open-first','offsets':[0,1,4],'note':'plain Text; production first-line 1em indent'},
            {'id':'case-open-paren','offsets':[0,1,4],'note':'plain Text; opening parenthesis'},
            {'id':'case-open-double','offsets':[0,1,4],'note':'plain Text; double corner bracket'},
            {'id':'case-open-square','offsets':[0,1,5],'note':'plain Text; square bracket'},
            {'id':'case-author-open','offsets':[0,1,2,3],'note':'plain Text; authored U+3000 preserved'},
            {'id':'case-two-indent','offsets':[0,1,2],'note':'plain Text; authored text-indent:2em'},
            {'id':'case-plain-metrics','offsets':list(range(len(next(case['text'] for case in sample_cases if case['id'] == 'plain-metrics')))),'note':'plain Text; authored text-indent:0; no inline boundaries'},
            {'id':'case-open-wrap','note':'each UTF-16 offset in Text; detect natural wrapping by rect coordinates'},
            {'id':'case-open-br','note':'walk direct Text children around br; no added glyph wrappers'},
        ]}
    (output_dir / 'cases.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'PASS: five font pages + selected index; {len(sample_cases)} cases each; source text retained; no unexpanded tokens')
    print(output_dir / 'index.html')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, default=ROOT)
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'preview/punctuation')
    parser.add_argument('--font', choices=tuple(PAGES), default='Seiji', help='Font shown by index.html; all five font pages are generated.')
    args = parser.parse_args()
    build(args.source_root.resolve(), args.output_dir.resolve(), args.font)


if __name__ == '__main__':
    main()

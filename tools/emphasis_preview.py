#!/usr/bin/env python3
"""Compare Japanese emphasis marks through the actual Nagame theme.

The Japanese mode uses the production theme's implementation unchanged.
The native select only suppresses its mark styles for comparison and requests
Nagame's existing resize layout; the preview controls never rewrite text.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from html import escape
import importlib.util
import json
import re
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
MODES = ('current', 'japanese')
CSS = '''
.emphasis-audit { margin:1rem auto; padding:.75rem 0; border-bottom:1px solid var(--rule); color:var(--muted); font:13px/1.7 var(--font-ui); writing-mode:horizontal-tb; }
.emphasis-audit h1 { margin:0 0 .4rem; color:var(--ink); font:600 16px/1.6 var(--font-ui); }
.emphasis-audit p { margin:.35rem 0; }
.emphasis-audit label { display:block; margin:.5rem 0; }
.emphasis-audit select { margin-inline-start:.5rem; max-width:100%; padding:.2rem; font:inherit; color:var(--ink); background:var(--paper); }
.emphasis-audit nav { display:flex; flex-wrap:wrap; gap:.35rem; margin:.5rem 0; }
.emphasis-audit nav a, .emphasis-audit nav span { padding:.15rem .5rem; border:1px solid var(--rule); border-radius:3px; color:inherit; text-decoration:none; }
.emphasis-audit nav [aria-current] { border-color:var(--ink); color:var(--ink); }
.typeset [data-emphasis-case]:not([data-emphasis-case="long"]) { text-align:start; text-align-last:start; }
.emphasis-case-label { color:var(--muted); font-family:var(--font-ui); font-size:.8125em; font-weight:400; }
.emphasis-probe { outline:1px solid color-mix(in srgb,var(--link) 22%,transparent); }
/* The Japanese mode uses production phrase detection and numeric treatment. */
html[data-emphasis-mode="current"] .typeset .nagame-japanese-emphasis {
  font-style:inherit;
  text-emphasis:none;
}
html[data-emphasis-mode="current"] .typeset .nagame-auto-number {
  text-combine-upright:none;
  text-orientation:mixed;
}
@media print { .emphasis-audit { display:none; } }
'''
SCRIPT = '''<script>
(() => {
  'use strict';
  const control = document.getElementById('emphasis-select');
  const status = document.getElementById('emphasis-status');
  const query = new URLSearchParams(location.search).get('emphasis');
  if (query === 'current' || query === 'japanese') control.value = query;
  function apply() {
    document.documentElement.dataset.emphasisMode = control.value;
    const supported = typeof Intl.Segmenter === 'function' && CSS.supports('text-emphasis', 'filled sesame') && CSS.supports('text-emphasis-position', 'over right');
    status.textContent = supported ? '傍点の指定に対応しています。語句全体の傍点、数字の向き、ルビとの位置を比較してください。'
      : 'このブラウザでは語句全体の傍点処理を使えないため、元の太字・斜体で表示します。';
    status.dataset.supported = supported ? 'true' : 'false';
    requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
  }
  control.addEventListener('change', apply);
  apply();
})();
</script>'''
SCRIPT = SCRIPT.encode('ascii', 'backslashreplace').decode('ascii')


def load_runtime(source_root: Path):
    spec = importlib.util.spec_from_file_location('nagame_emphasis_preview_runtime', source_root / 'tools/preview.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def samples(runtime) -> tuple[list[dict], str]:
    excerpt = '住みにくき世から、住みにくき煩いを引き抜いて、ありがたい世界をまのあたりに写すのが詩である、画である。あるは音楽と彫刻である。'
    cases = [
        ('italic-japanese', '斜体ボタンの和文（i）', 'ここに<i id="probe-i-japanese" class="emphasis-probe">詩人という天職</i>が出来て、ここに画家という使命が降る。'),
        ('semantic-em', '強調の和文（em）', 'あらゆる芸術の士は<i>人の世を長閑にし</i>、<em id="probe-em-japanese" class="emphasis-probe">人の心を豊かにする</em>が故に尊とい。'),
        ('bold', '太字は維持（strong・b）', 'ここに<strong id="probe-strong" class="emphasis-probe">詩人という天職</strong>が出来て、ここに<b id="probe-b" class="emphasis-probe">画家という使命</b>が降る。'),
        ('plain', '強調指定のない和文', 'ただまのあたりに見れば、そこに<span id="probe-plain" class="emphasis-probe">詩も生き、歌も湧く</span>。'),
        ('latin', '欧文の書名（i）', '<i id="probe-i-latin" class="emphasis-probe">The Book of Tea</i>'),
        ('latin-brackets', '和文の括弧で囲んだ欧文', '<i id="probe-i-latin-brackets" class="emphasis-probe">「The Book of Tea」</i>'),
        ('latin-language', '言語を明示した欧文（i）', '<i id="probe-i-en" class="emphasis-probe" lang="en">The Book of Tea</i>'),
        ('mixed', '和欧混在の斜体（i）', '<i id="probe-i-mixed" class="emphasis-probe">草枕 Kusamakura</i>'),
        ('accented', '分解したアクセント付き欧文', '<i id="probe-i-accented" class="emphasis-probe">cafe\u0301 nai\u0308ve</i>'),
        ('supplementary', '補助漢字と異体字セレクター', '<i id="probe-i-supplementary" class="emphasis-probe">\U00020bb7野と葛\U000e0100の葉</i>'),
        ('halfwidth-kana', '半角カナを含む和文', '<i id="probe-i-halfwidth" class="emphasis-probe">ｶﾀｶﾅと漢字</i>'),
        ('nested', '強調要素の入れ子', '<em id="probe-nested-em" class="emphasis-probe">詩も<i id="probe-nested-i">生き、歌も</i>湧く。<em id="probe-nested-latin">Verse</em></em>'),
        ('latin-link', 'リンクをまたぐ欧文', '<i id="probe-i-english-link" class="emphasis-probe">The <a id="probe-english-link" href="https://www.aozora.gr.jp/cards/000238/card1276.html">Book</a> of Tea</i>'),
        ('digits', '半角数字と全角数字', '<i id="probe-i-digits" class="emphasis-probe">第12巻と２０２６年、<span id="probe-fullwidth-expression">Ａ＋Ｂ</span>と<span id="probe-fullwidth-percent">１０％</span></i>'),
        ('dates', '強調の先頭にある数字', '<i id="probe-i-dates" class="emphasis-probe">12月12日</i>'),
        ('number-lengths', '一桁・二桁・三桁・四桁', '<i id="probe-i-number-lengths" class="emphasis-probe">第3巻、第12巻、第123巻、第2026巻</i>'),
        ('number-tail', '強調の末尾にある数字', '<i id="probe-i-number-tail" class="emphasis-probe">第12</i>'),
        ('protected-numbers', '型番・単位・百分率・小数・年・URL', '<i id="probe-i-protected-numbers" class="emphasis-probe">和文 A12 10kg 10% 3.14 2026 https://example.com/12</i>'),
        ('numeric-only', '数字だけの独立した斜体指定', '第<i id="probe-i-numeric-only" class="emphasis-probe">12</i>巻'),
        ('manual-tcy', '明示した縦中横を保持', '<i id="probe-i-manual-tcy" class="emphasis-probe">第<span id="probe-manual-tcy" class="tcy">12</span>巻</i>'),
        ('code-barrier', 'コードを挟む数字', '<i id="probe-i-code-barrier" class="emphasis-probe">和文12<code id="probe-code-barrier">abc</code>巻</i>'),
        ('split-number', '数字の途中にリンクがある場合', '<i id="probe-i-split-number" class="emphasis-probe">第1<a id="probe-split-number-link" href="https://example.com/2">2</a>巻</i>'),
        ('mixed-link', '和文とリンク先の欧文を同じ指定に含む', '<i id="probe-i-mixed-link" class="emphasis-probe">草枕 <a id="probe-mixed-link" href="https://www.aozora.gr.jp/cards/000148/card776.html">Kusamakura</a></i>'),
        ('separate-ranges', '和文と欧文を別々に指定', '<i id="probe-i-separate-japanese" class="emphasis-probe">草枕</i> <i id="probe-i-separate-latin" class="emphasis-probe">Kusamakura</i>'),
        ('ruby-reading-only', 'ルビの読みだけに和文がある場合', '<i id="probe-i-ruby-reading-only" class="emphasis-probe"><ruby id="probe-ruby-reading-only">Tea<rt id="probe-rt-reading-only"><em id="probe-rt-em-reading-only">ちゃ</em></rt></ruby></i>'),
        ('ruby', 'ルビを含む強調', '<em id="probe-em-ruby" class="emphasis-probe">人の世を<ruby id="probe-ruby">長閑<rt id="probe-rt"><em id="probe-rt-em">のどか</em></rt></ruby>にし</em>、人の心を豊かにする。'),
        ('link', 'リンクを含む強調', '<em id="probe-em-link" class="emphasis-probe">そこに<a id="probe-link" href="https://www.aozora.gr.jp/cards/000148/card776.html">詩も生き、歌も湧く</a></em>。'),
        ('punctuation', '句読点と入力済み空白', '<em id="probe-em-punctuation" class="emphasis-probe">詩である、画である。 あるは　音楽と彫刻である。</em>'),
        ('code', 'コード類は傍点の対象外', '<em id="probe-em-code">詩である。<code id="probe-code"><i id="probe-code-i">const verse = 1;</i></code>画である。<kbd id="probe-kbd">A</kbd><samp id="probe-samp">sample</samp></em>'),
        ('long', '行をまたぐ強調', '<em id="probe-em-long">' + excerpt * 4 + '</em>'),
        ('caption', '短い横組キャプション', '<i id="probe-caption-i" class="emphasis-probe">詩も生き、歌も湧く</i>。'),
    ]
    result = []
    body = ['<h2 id="case-heading" data-emphasis-case="heading"><span class="emphasis-prose"><b id="probe-heading-bold">見出しの太字</b>と<em id="probe-heading-em">強調</em></span></h2>']
    result.append({'id':'heading', 'label':'見出し', 'text':'見出しの太字と強調'})
    for name, label, content in cases:
        inner = '<span class="emphasis-case-label">' + escape(label) + '：</span>' + content
        if name == 'caption':
            body.append('<figure class="tmblr-full"><img src="' + runtime.graphic(width=400, height=120) + '" width="400" height="120" alt="横組の説明文を比較するための図形"><figcaption id="case-caption" data-emphasis-case="caption">' + inner + '</figcaption></figure>')
        else:
            body.append('<p id="case-' + name + '" data-emphasis-case="' + name + '"><span class="emphasis-prose">' + inner + '</span></p>')
        result.append({'id':name, 'label':label, 'text':runtime.plain(inner)})
    body.append('<p class="source">和文の出典：夏目漱石『草枕』第一章（ルビ省略・一部に表示確認用のルビを追加）。入力：柴田卓治、校正：伊藤時也。<a href="https://www.aozora.gr.jp/cards/000148/card776.html">青空文庫・作品カード</a>／<a href="https://www.aozora.gr.jp/cards/000148/files/776_14941.html">本文</a>。太字・斜体・傍点は原文の指定ではなく、表示確認のために付けています。欧文・コード・文字種の例は表示確認用に作成しています。</p>')
    return result, ''.join(body)


def controls(runtime, font: str) -> str:
    links = []
    for name, filename in PAGES.items():
        label = escape(runtime.FONT_LABELS[name])
        links.append('<span aria-current="page">' + label + '</span>' if name == font else '<a href="' + filename + '">' + label + '</a>')
    return ('<aside class="emphasis-audit shell"><h1>長雨：語句全体の傍点と数字</h1>'
        '<label for="emphasis-select">強調の表示<select id="emphasis-select">'
        '<option value="current">すべて斜体（比較用）</option>'
        '<option value="japanese" selected>和文を含む語句全体を傍点</option></select></label>'
        '<nav aria-label="書体の比較">' + ''.join(links) + '</nav>'
        '<p><output id="emphasis-status" aria-live="polite"></output></p>'
        '<p>一つの斜体指定に仮名・漢字が含まれる場合は、英数字も含めた語句全体を通常体と傍点で表示します。'
        '欧文だけを独立して指定した場合は斜体を保ちます。em要素も同じ扱いです。</p>'
        '<p>和文を含む強調では、独立した一桁の半角数字を正立、二桁を縦中横にします。'
        '型番・単位・小数・三桁以上の数値は自動で縦中横にしません。'
        'ルビの読みは、比較用の斜体表示でも通常体です。</p>'
        '<p>本番テーマと同じ処理で、和欧混在、アクセント付き文字、異体字、半角カナ、'
        'ルビ、リンク、入れ子を表示します。太字と横組キャプションは対照例です。薄い枠は計測用です。'
        '「すべて斜体」は傍点と数字の自動処理を抑止する比較用の表示で、直前の公開版の再現ではありません。</p>'
        '<p>この見本からテーマや投稿を保存する操作はありません。<a href="cases.json">比較条件</a>／'
        '<a href="https://github.com/tumblr/docs/blob/master/npf-spec.md#inline-formatting-within-a-text-block">Tumblrの書式仕様</a>。'
        '表示用の要素を加えますが、文字列とリンク先は変えません。本文の強調は表示確認用に付けたものです。</p></aside>')


def build(source_root: Path, output_dir: Path, selected_font: str = 'Seiji') -> None:
    runtime = load_runtime(source_root)
    template = (source_root / 'nagame-theme.html').read_text(encoding='utf-8')
    settings = runtime.MetaSettings()
    settings.feed(template)
    stacks = runtime.font_stacks(settings)
    sample_cases, body = samples(runtime)
    probe_ids = re.findall(r'\bid="(probe-[^"]+)"', body)
    if len(probe_ids) != len(set(probe_ids)):
        raise ValueError('Duplicate measurement probe ID')
    post = deepcopy(runtime.fixtures()[0])
    post.update({'Title':'傍点による強調', 'Body':runtime.Raw(body), 'PostID':'emphasis',
        'Permalink':'#post-emphasis', 'TagsAsClasses':'', '_tags':[]})
    output_dir.mkdir(parents=True, exist_ok=True)
    nodes = runtime.parse(template)
    for font, filename in PAGES.items():
        context = dict(settings.defaults)
        for key in list(context):
            if key.startswith('if:') and runtime.normalized(key[3:]) == 'inkbleed':
                context[key] = '0'
        context.update({'select:Font':runtime.Raw(stacks[font]), 'select:LineLength':'26rem',
            'select:Color mode':'light', 'if:InkBleed':'0', 'Title':'長雨', 'Name':runtime.BLOG_NAME,
            'Description':runtime.Raw('<p>語句全体の強調と数字の向き、ルビ、リンクを比較します。</p>'),
            'MetaDescription':'長雨の傍点と斜体を比較する見本。', 'Favicon':runtime.graphic(),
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
            if page.count('data-emphasis-case="' + case['id'] + '"') != 1:
                raise ValueError('Sample missing or duplicated: ' + case['id'])
        for probe in probe_ids:
            if page.count('id="' + probe + '"') != 1:
                raise ValueError('Measurement probe missing or duplicated: ' + probe)
        page = page.replace('nagame-color-mode', 'nagame-emphasis-preview-' + font)
        reset = '<script>try{localStorage.removeItem(' + json.dumps('nagame-emphasis-preview-' + font) + ')}catch(_){}</script>'
        page = page.replace('<script>', reset + '<script>', 1)
        page = page.replace('</head>', '<style>' + runtime.NPF_DEFAULT_CSS + '</style><style>' + CSS + '</style></head>', 1)
        page = page.replace('<nav class="site-nav shell"', controls(runtime, font) + '<nav class="site-nav shell"', 1)
        page = page.replace('</body>', SCRIPT + '</body>')
        page = page.replace('<body ', '<body data-emphasis-font="' + font + '" ', 1)
        (output_dir / filename).write_text(page, encoding='utf-8')
        if font == selected_font:
            (output_dir / 'index.html').write_text(page, encoding='utf-8')
    manifest = {'theme':'nagame-theme.html','default_font':selected_font,'pages':PAGES,
        'modes':list(MODES),'default_mode':'japanese','scope':'.typeset .nagame-japanese-emphasis',
        'excluded':['rt','code','kbd','samp','pre'],'cases':sample_cases,'post_id':'emphasis',
        'source_characters_unchanged':True,'uses_production_emphasis':True,'preview_has_save_action':False,
        'emphasis_unit':'outermost i or em; ruby readings and code excluded from language detection',
        'number_policy':'independent ASCII one-digit upright and two-digit TCY within Japanese emphasis; manual TCY retained',
        'ruby_reading_style':'normal', 'probe_ids':probe_ids}
    (output_dir / 'cases.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'PASS: five font pages + selected index; {len(sample_cases)} cases each; no unexpanded tokens')
    print(output_dir / 'index.html')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root',type=Path,default=ROOT)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'preview/emphasis')
    parser.add_argument('--font',choices=tuple(PAGES),default='Seiji')
    args = parser.parse_args()
    build(args.source_root.resolve(),args.output_dir.resolve(),args.font)


if __name__ == '__main__':
    main()

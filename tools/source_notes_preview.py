#!/usr/bin/env python3
"""Preview small source notes through the unchanged production Nagame runtime.

Only fixture CSS and a preview-only full-SMALL paragraph detector are added.
No production source is patched. Mode changes reload before initial layout.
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
PAGES = {'System':'system.html', 'Seiji':'seiji.html',
         'SystemGothic':'system-gothic.html', 'SeijiGothic':'seiji-gothic.html'}
INIT = '''<script>
(() => {
  const mode = new URLSearchParams(location.search).get('sources');
  document.documentElement.dataset.sourceMode = mode === 'current' ? 'current' : 'proposed';
})();
</script>'''
NOTE_SCRIPT = '''<script>
(() => {
  'use strict';
  if (document.documentElement.dataset.sourceMode !== 'proposed') return;
  document.querySelectorAll('.post-content p, .post-caption p').forEach(paragraph => {
    if (paragraph.closest('.source, pre, code, kbd, samp, script, style, template, noscript') ||
        !paragraph.querySelector('small') || !paragraph.textContent.trim() ||
        paragraph.querySelector('img, picture, audio, video, iframe, embed, object, svg, math, input, button, textarea, select')) return;
    const walker = document.createTreeWalker(paragraph, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      if (!walker.currentNode.data.trim()) continue;
      const small = walker.currentNode.parentElement.closest('small');
      if (!small || !paragraph.contains(small)) return;
    }
    paragraph.classList.add('nagame-small-note');
  });
})();
</script>'''
CONTROL_SCRIPT = '''<script>
(() => {
  const mode = document.documentElement.dataset.sourceMode;
  document.querySelectorAll('[data-source-font-link]').forEach(link => {
    const url = new URL(link.href);
    url.searchParams.set('sources', mode);
    link.href = url.href;
  });
  document.querySelectorAll('[data-source-mode-link]').forEach(link => {
    if (link.dataset.sourceModeLink === mode) link.setAttribute('aria-current', 'page');
  });
  document.getElementById('source-mode-name').textContent = mode === 'current' ? '\u73fe\u884c' : '\u63d0\u6848';
})();
</script>'''
CONTROL_SCRIPT = CONTROL_SCRIPT.encode('ascii', 'backslashreplace').decode('ascii')
PREVIEW_CSS = '''
.source-audit,.source-case-intro { margin:1rem auto; color:var(--muted); font:13px/1.7 var(--font-ui); writing-mode:horizontal-tb; }
.source-audit { padding-block:.75rem; border-bottom:1px solid var(--rule); }
.source-audit h1 { margin:0; font:600 18px/1.6 var(--font-ui); color:var(--ink); }
.source-audit p { margin:.5rem 0; }
.source-audit nav { display:flex; flex-wrap:wrap; gap:.4rem; margin:.5rem 0; }
.source-audit nav a,.source-audit nav span { border:1px solid var(--rule); border-radius:3px; padding:.2rem .6rem; color:inherit; text-decoration:none; }
.source-audit nav [aria-current] { border-color:var(--ink); color:var(--ink); }
.source-audit ol { display:flex; flex-wrap:wrap; gap:.3rem 1.5rem; padding-left:1.5rem; }
.source-case-intro { border-top:1px solid var(--rule); padding-top:1rem; }
.source-case-intro h2 { margin:0; font:600 14px/1.7 var(--font-ui); color:var(--ink); }
.source-case-intro p { margin:.2rem 0; }
@media print { .source-audit,.source-case-intro { display:none; } }
'''


def load_runtime(source_root: Path):
    spec = importlib.util.spec_from_file_location('nagame_source_notes_preview_runtime', source_root/'tools/preview.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def controls(runtime, font: str, cases: list[dict]) -> str:
    fonts = ''.join('<span aria-current="page">' + escape(runtime.FONT_LABELS[name]) + '</span>'
        if name == font else '<a data-source-font-link href="' + filename + '">' + escape(runtime.FONT_LABELS[name]) + '</a>'
        for name, filename in PAGES.items())
    menu = ''.join('<li><a href="#post-note-' + case['id'] + '">' + escape(case['label']) + '</a></li>' for case in cases)
    return ('<aside class="source-audit shell"><h1>長雨：小さい注記と出典</h1>'
        '<nav aria-label="表示の比較"><a data-source-mode-link="current" href="?sources=current">現行</a>'
        '<a data-source-mode-link="proposed" href="?sources=proposed">提案</a></nav>'
        '<p>現在の表示：<span id="source-mode-name">提案</span></p>'
        '<nav aria-label="書体の比較">' + fonts + '</nav>'
        '<p>書名・著者名・刊行事項・資料番号は、すべて表示確認用の架空データです。'
        '本文も仮の短文です。実作品の引用はありません。図版は色面です。</p>'
        '<p>提案では、段落全体が small の場合だけ小さい注記として表示します。'
        '出典の自動推定はしません。本文の途中の small は従来通りです。</p>'
        '<p>source クラスと cite は、今回のTumblr下書き保存では残りませんでした。'
        'small とリンクは保持されました。class と cite の例は互換性確認用です。</p>'
        '<p>提案では cite 独自の斜体を解除し、親要素の書式を継承します。外側の em などの強調は保ちます。</p>'
        '<p>このページには、テーマや投稿を保存・更新・公開する機能はありません。'
        '<a href="README.txt">条件と注意点</a>／<a href="cases.json">比較条件</a></p><ol>' + menu + '</ol></aside>')


def build(source_root: Path, output: Path, font: str = 'Seiji') -> None:
    runtime = load_runtime(source_root)
    fixture_dir = source_root/'tools/fixtures/source-notes'
    cases = json.loads((fixture_dir/'cases.json').read_text(encoding='utf-8'))
    plain_case = next(case for case in cases if case['id'] == 'plain')
    plain_case['body'] += (
        '<p id="plain-cite-em-latin"><em id="em-cite-latin"><cite id="cite-em-latin">A Record of Gardens</cite></em></p>'
        '<p id="plain-cite-em-japanese"><em id="em-cite-japanese">『<cite id="cite-em-japanese">庭と茶室の記録</cite>』</em></p>')
    plain_case['description'] += ' em 内の cite は外側の強調を継承。'
    if len({case['id'] for case in cases}) != len(cases):
        raise ValueError('Duplicate case ID')
    theme = (source_root/'nagame-theme.html').read_text(encoding='utf-8')
    if not theme.endswith('\n'):
        raise ValueError('Unexpected production theme')
    settings = runtime.MetaSettings()
    settings.feed(theme)
    stacks = runtime.font_stacks(settings)
    nodes = runtime.parse(theme)
    fixtures = runtime.fixtures()
    bases = {kind:next(post for post in fixtures if post['_type'] == kind) for kind in ['text','photo','quote']}
    posts = []
    graphic = runtime.graphic(width=500,height=240)
    portrait = runtime.graphic(width=180,height=360)
    thin = runtime.graphic(width=72,height=360)
    body_ids = []
    for case in cases:
        kind = case['kind']
        post = deepcopy(bases[kind])
        ident = 'note-' + case['id']
        post.update({'PostID':ident, 'Permalink':'#post-' + ident, 'RelativePermalink':'#post-' + ident,
            'Title':case['label'] if kind == 'text' else '', 'PostSummary':case['label'],
            'Body':runtime.Raw(case.get('body','').replace('{graphic}',graphic).replace('{portrait}',portrait).replace('{thin}',thin)),
            'Caption':runtime.Raw(case.get('caption','')), 'Quote':runtime.Raw(case.get('quote','')),
            'Source':runtime.Raw(case.get('source','')), 'TagsAsClasses':'', '_tags':[],
            'ReplyCount':'0','ReblogCount':'0','LikeCount':'0','NoteCount':'0', 'Length':'short'})
        post['_blocks'].update({'postnotes':False, 'date':False, 'notecount':False})
        for size in (75,100,250,400,500,540,700,1280):
            post['PhotoURL-' + str(size)] = graphic
        post.update({'PhotoURL-HighRes':graphic, 'PhotoURL-Highres':graphic,
            'PhotoWidth-1280':'500','PhotoHeight-1280':'240','PhotoAlt':'表示確認用の色面',
            'LinkOpenTag':runtime.Raw(''),'LinkCloseTag':runtime.Raw('')})
        posts.append(post)
        markup = ''.join(str(post.get(key,'')) for key in ['Body','Caption','Quote','Source'])
        case['expected_text'] = runtime.plain(markup)
        case['expected_hrefs'] = re.findall(r'href="([^"]+)"', markup)
        case['probe_ids'] = re.findall(r'\bid="([^"]+)"', markup)
        body_ids.extend(case['probe_ids'])
    if len(set(body_ids)) != len(body_ids):
        raise ValueError('Duplicate fixture probe ID')
    output.mkdir(parents=True,exist_ok=True)
    proposal = (fixture_dir/'proposal.css').read_text(encoding='utf-8')
    for current_font, filename in PAGES.items():
        context = dict(settings.defaults)
        context.update({'select:Font':runtime.Raw(stacks[current_font]), 'select:LineLength':'26rem',
            'select:Color mode':'light','if:Ink bleed':'0','Title':'長雨','Name':runtime.BLOG_NAME,
            'Description':runtime.Raw('<p>本文と出典の間隔、書名、リンク、小字を比較します。</p>'),
            'MetaDescription':'長雨の出典書式を比較する見本。','Favicon':runtime.graphic(),
            'PortraitURL-64':runtime.graphic(width=64,height=64),'PortraitURL-96':runtime.graphic(width=96,height=96),
            'AvatarShape':'circle','RSS':'#rss','BlogURL':'index.html','BlogLanguage':'ja','CopyrightYears':'2014–2026',
            'CustomCSS':runtime.Raw(''),'SearchQuery':'','_posts':posts,'_pages':[],
            '_blocks':{'showtitle':True,'showdescription':True,'showavatar':True,'indexpage':True,
                'permalinkpage':False,'pagination':False,'permalinkpagination':False,'daypagination':False,
                'daypage':False,'postsummary':False,'searchpage':False,'nosearchresults':False,'tagpage':False,
                'haspages':False,'askenabled':False,'submissionsenabled':False}})
        page = runtime.render(nodes,context)
        if runtime.BLOCK.search(page) or runtime.VARIABLE.search(page):
            raise ValueError('Unexpanded theme token in ' + filename)
        for ident in body_ids:
            if page.count('id="' + ident + '"') != 1:
                raise ValueError('Missing or duplicated probe ' + ident)
        page = page.replace('<html ', '<html data-source-mode="proposed" ', 1)
        page = page.replace('<head>', '<head>' + INIT, 1)
        page = page.replace('nagame-color-mode', 'nagame-source-notes-' + current_font)
        page = page.replace('</head>', '<style>' + runtime.NPF_DEFAULT_CSS + '</style><style>' + PREVIEW_CSS + proposal + '</style></head>', 1)
        page = page.replace('<nav class="site-nav shell"', controls(runtime,current_font,cases) + '<nav class="site-nav shell"', 1)
        for case in cases:
            needle = '<article id="post-note-' + case['id'] + '"'
            intro = '<header class="source-case-intro"><h2>' + escape(case['label']) + '</h2><p>' + escape(case['description']) + '</p></header>'
            if page.count(needle) != 1:
                raise ValueError('Missing article ' + case['id'])
            page = page.replace(needle, intro + '<article data-source-case="' + case['id'] + '" id="post-note-' + case['id'] + '"', 1)
        runtime_offset = page.rfind('<script>')
        if runtime_offset < 0:
            raise ValueError('Missing production runtime script')
        page = page[:runtime_offset] + NOTE_SCRIPT + page[runtime_offset:]
        page = page.replace('</body>', CONTROL_SCRIPT + '</body>', 1)
        (output/filename).write_text(page,encoding='utf-8')
        if current_font == font:
            (output/'index.html').write_text(page,encoding='utf-8')
    manifest = {'theme':'nagame-theme.html','production_source_modified':False,'default_font':font,'pages':PAGES,
        'modes':['current','proposed'],'default_mode':'proposed','cases':cases,
        'proposed_detection':'nonempty P whose significant text nodes are all descendants of SMALL; mixed ordinary text excluded',
        'proposed_note_class':'nagame-small-note','legacy_author_classes_not_guaranteed':True,
        'source_text_and_hrefs_unchanged':True,'preview_has_save_action':False,
        'caption_width_policy':{'minimum':'18rem','available_width_cap':True,'unframed_only':True,'image_size_unchanged':True,
            'probes':{'landscape':['figure-unframed-landscape','image-unframed-landscape','caption-figure'],
                'portrait':['figure-unframed-portrait','image-unframed-portrait','caption-figure-portrait'],
                'thin':['figure-unframed-thin','image-unframed-thin','caption-figure-thin','alt-figure-thin'],
                'framed':['figure-framed','image-framed','caption-figure-framed']}},
        'expected_proposed_note_ids':sorted(['source-short','source-long','source-multiple-one',
            'source-multiple-two','source-multiple-three','normalized-link-one','normalized-link-two',
            'source-figure','source-figure-portrait','source-figure-thin','source-figure-framed','source-caption-short','source-caption-long','plain-small'])}
    (output/'cases.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    shutil.copy2(fixture_dir/'README.txt',output/'README.txt')
    shutil.copy2(fixture_dir/'proposal.css',output/'proposal.css')
    shutil.copy2(source_root/'LICENSE.txt',output/'LICENSE.txt')
    print(f'PASS: {len(cases)} cases; four font pages + selected index; production runtime unchanged')
    print(output/'index.html')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root',type=Path,default=ROOT)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'preview/source-notes')
    parser.add_argument('--font',choices=tuple(PAGES),default='Seiji')
    args = parser.parse_args()
    build(args.source_root.resolve(),args.output_dir.resolve(),args.font)


if __name__ == '__main__':
    main()

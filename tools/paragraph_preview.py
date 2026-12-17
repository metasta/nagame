#!/usr/bin/env python3
"""Compare a one-character paragraph indent using the actual Nagame renderer.

Production classification is used unchanged. A mode change reloads the page
so figure/layout caches are never reused across the two paragraph policies.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from html import escape
import importlib.util
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
PAGES = {'System':'system.html', 'Seiji':'seiji.html',
    'SystemGothic':'system-gothic.html', 'SeijiGothic':'seiji-gothic.html'}
MODES = ('current', 'book')
CSS = '''
.paragraph-audit { margin:1rem auto; padding:.75rem 0; border-bottom:1px solid var(--rule); color:var(--muted); font:13px/1.7 var(--font-ui); writing-mode:horizontal-tb; }
.paragraph-audit h1 { margin:0 0 .4rem; color:var(--ink); font:600 16px/1.6 var(--font-ui); }
.paragraph-audit p { margin:.35rem 0; }
.paragraph-audit label { display:block; margin:.5rem 0; }
.paragraph-audit select { margin-inline-start:.5rem; max-width:100%; padding:.2rem; font:inherit; color:var(--ink); background:var(--paper); }
.paragraph-audit nav { display:flex; flex-wrap:wrap; gap:.35rem; margin:.5rem 0; }
.paragraph-audit nav a, .paragraph-audit nav span { padding:.15rem .5rem; border:1px solid var(--rule); border-radius:3px; color:inherit; text-decoration:none; }
.paragraph-audit nav [aria-current] { border-color:var(--ink); color:var(--ink); }
.paragraph-preview-existing-css-indent { text-indent:2em; }
html[data-paragraph-mode="current"] .typeset p.nagame-prose-indent { text-indent:0; }
html[data-paragraph-mode="current"] .typeset p.nagame-prose-paragraph + p.nagame-prose-paragraph { margin-block-start:.75em; }
@media print { .paragraph-audit { display:none; } }
'''
HEAD_SCRIPT = '''<script>
(() => {
  const query = new URLSearchParams(location.search).get('paragraph');
  document.documentElement.dataset.paragraphMode = query === 'current' ? 'current' : 'book';
})();
</script>'''
SCRIPT = '''<script>
(() => {
  'use strict';
  const control = document.getElementById('paragraph-select');
  const status = document.getElementById('paragraph-status');
  const mode = document.documentElement.dataset.paragraphMode;
  control.value = mode;
  const eligible = document.querySelectorAll('.nagame-prose-paragraph').length;
  const existing = document.querySelectorAll('.nagame-prose-paragraph:not(.nagame-prose-indent)').length;
  const probes = [...document.querySelectorAll('p[data-expected-indent]')];
  const failed = probes.filter(p => {
    const css = getComputedStyle(p);
    const indent = mode === 'book' && p.dataset.expectedIndent === 'auto' ? parseFloat(css.fontSize) : 0;
    const note = ['start','end'].includes(p.dataset.expectedIndent);
    const wrongNote = note && (css.textAlign !== p.dataset.expectedIndent ||
      getComputedStyle(p.querySelector('small')).fontSize !== css.fontSize ||
      parseFloat(css.fontSize) >= parseFloat(getComputedStyle(p.parentElement).fontSize));
    const link = p.querySelector('a');
    const wrongLink = p.hasAttribute('data-link-label') &&
      (link?.textContent !== p.dataset.linkLabel || link?.getAttribute('href') !== '#case-indent-policy');
    return wrongLink || wrongNote || p.classList.contains('nagame-small-note') !== note ||
      p.textContent !== p.dataset.expectedText || parseFloat(css.textIndent) !== indent ||
      p.classList.contains('nagame-prose-indent') !== (p.dataset.expectedIndent === 'auto') ||
      p.querySelectorAll('br').length !== Number(p.dataset.expectedBreaks);
  });
  status.textContent = '対象は' + eligible + '段落。うち' + existing + '段落は空白または天付きの指定を優先します。' +
    (failed.length ? '要確認 ' + failed.map(p => p.id).join(', ') : '字下げの検査 ' + probes.length + '件に合格。');
  document.querySelectorAll('.paragraph-audit nav a[data-font-link]').forEach(link => {
    const url = new URL(link.getAttribute('href'), location.href);
    url.searchParams.set('paragraph', mode);
    link.href = url.href;
  });
  control.addEventListener('change', () => {
    const url = new URL(location.href);
    url.searchParams.set('paragraph', control.value);
    location.assign(url.href);
  });
})();
</script>'''
SCRIPT = SCRIPT.encode('ascii', 'backslashreplace').decode('ascii')


def load_runtime(source_root: Path):
    spec = importlib.util.spec_from_file_location('nagame_paragraph_preview_runtime', source_root/'tools/preview.py')
    runtime = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = runtime
    spec.loader.exec_module(runtime)
    return runtime


def samples(runtime):
    prose = [
        '越す事のならぬ世が住みにくければ、住みにくい所をどれほどか、寛容て、束の間の命を、束の間でも住みよくせねばならぬ。',
        'ここに詩人という天職が出来て、ここに画家という使命が降る。あらゆる芸術の士は人の世を長閑にし、人の心を豊かにするが故に尊とい。',
        '住みにくき世から、住みにくき煩いを引き抜いて、ありがたい世界をまのあたりに写すのが詩である、画である。あるは音楽と彫刻である。',
    ]
    tea = '茶室（数寄屋）は単なる小家で、それ以外のものをてらうものではない、いわゆる茅屋に過ぎない。数寄屋の原義は「好き家」である。'
    records = []
    def p(name, content, attrs=''):
        return '<p id="probe-' + name + '"' + attrs + '>' + content + '</p>'
    def case(name, label, body, policy='ordinary'):
        records.append({'id':name,'label':label,'policy':policy,'text':runtime.plain(body)})
        return '<section id="case-' + name + '" data-paragraph-case="' + name + '" class="paragraph-preview-scope"><h3 class="paragraph-preview-case-label">' + escape(label) + '</h3>' + body + '</section>'
    def probe(name, content, expected, indent='auto', attrs=''):
        spec = (' data-expected-indent="' + indent + '" data-expected-text="' + escape(expected) +
                '" data-expected-breaks="' + str(content.count('<br>')) + '"')
        return p(name, content, attrs + spec)
    def linked(name, content, expected, indent, label):
        return probe(name, content, expected, indent, ' data-link-label="' + escape(label) + '"')
    def link(content):
        return '<a href="#case-indent-policy">' + content + '</a>'
    marker = '［＃天付き］'
    word = '春雨'
    lines = '春雨<br>五月雨'
    verse = '春雨五月雨'
    body = [
        case('indent-policy','改行と初行の字下げ',
             probe('auto',word,word) + probe('break',lines,verse) +
             probe('flush',marker+word,word,'flush') + probe('flush-break',marker+lines,verse,'flush') +
             probe('after-flush',word,word) + probe('space-break','　'+lines,'　'+verse,'space') +
             probe('nbsp-break','&nbsp;'+lines,'\u00a0'+verse,'space') + probe('blank','<br>','','blank'),
             'indent-independent-of-breaks'),
        case('flush-inline','指定直後のルビ・リンク・強調',
             probe('flush-ruby',marker+'｜雨《あめ》','雨あめ','flush') +
             probe('flush-link',marker+'<a href="#case-indent-policy">春雨</a>',word,'flush') +
             probe('flush-bold',marker+'<strong>春雨</strong>',word,'flush'),
             'preserve-inline'),
        case('small-alignment','小さい文字の段落　下付きと天付き',
             probe('note-end','<small>春雨</small>',word,'end') +
             probe('note-start','<small>'+marker+word+'</small>',word,'start') +
             probe('note-outside',marker+'<small>春雨</small>',word,'start') +
             probe('note-break','<small>'+marker+lines+'</small>',verse,'start') +
             probe('note-link','<small>'+marker+'<a href="#case-indent-policy">春雨</a></small>',word,'start') +
             probe('note-split',marker+'<a href="#case-indent-policy"><small>春</small></a><small>雨</small>',word,'start') +
             probe('note-adjacent','<small>春雨</small>',word,'end') +
             probe('note-partial','<small>春</small>雨',word) +
             probe('note-partial-plain',marker+'<small>春</small>雨',word,'flush'),
             'small-alignment'),
        case('linked-flush','リンクの範囲と天付き',
             linked('link-included',link(marker+word),word,'flush',word) +
             linked('link-excluded',marker+link(word),word,'flush',word) +
             linked('link-inside-small','<small>'+link(marker+word)+'</small>',word,'start',word) +
             linked('small-inside-link',link('<small>'+marker+word+'</small>'),word,'start',word) +
             linked('link-before-small',link(marker+'<small>'+word+'</small>'),word,'start',word) +
             linked('link-after-small','<small>'+marker+link(word)+'</small>',word,'start',word) +
             linked('link-marker-outside',marker+link('<small>'+word+'</small>'),word,'start',word) +
             linked('link-partial',link(marker+'春')+'雨',word,'flush','春') +
             linked('link-code',link('<code>'+marker+'</code>春雨'),marker+word,'auto',marker+word) +
             linked('link-break',link(marker+'<br>'+word),marker+word,'auto',marker+word) +
             linked('link-repeated',link(marker+marker+word),marker+marker+word,'auto',marker+marker+word) +
             linked('link-whitespace',link(marker+'　'+word),marker+'　'+word,'auto',marker+'　'+word) +
             linked('link-split','［＃'+link('天付き］春雨'),marker+word,'auto','天付き］春雨'),
             'flush-link-scope'),
        case('small-literal','小さい文字で指定をそのまま表示する例',
             probe('note-code','<small><code>'+marker+'</code>春雨</small>',marker+word,'end') +
             linked('note-only-marker-linked',link('<small>'+marker+'</small>')+'<small>春雨</small>',marker+word,'end',marker) +
             probe('note-space','<small>'+marker+'　春雨</small>',marker+'　'+word,'end') +
             probe('note-repeat','<small>'+marker+marker+word+'</small>',marker+marker+word,'end') +
             probe('note-only','<small>'+marker+'</small>',marker,'end') +
             probe('note-middle','<small>春'+marker+'雨</small>','春'+marker+'雨','end') +
             probe('note-line','<small>'+marker+'</small><br><small>春雨</small>',marker+word,'end') +
             probe('note-preserve','<small>'+marker+word+'</small>',marker+word,'end',' class="nagame-preserve-paragraphs"') +
             probe('note-mixed-marker','<small>'+marker+'春</small>雨',marker+word),
             'small-literal'),
        case('marker-literal','指定をそのまま表示する例',
             ''.join(probe('literal-'+name,text,text) for name,text in [
                 ('inside',word+marker+word),('only',marker),('repeat',marker+marker+word),
                 ('after-space',marker+'　'+word),('narrow','[#天付き]'+word),
                 ('missing','［＃天付き'+word),('other','［天付き］'+word)]) +
             probe('literal-leading','　'+marker+word,'　'+marker+word,'space') +
             probe('literal-line',word+'<br>'+marker+word,word+marker+word) +
             probe('literal-before-break',marker+'<br>'+word,marker+word) +
             probe('literal-code','<code>'+marker+'</code>'+word,marker+word) +
             probe('literal-code-panel','<code>'+marker+lines+'</code>',marker+verse,'skip') +
             probe('literal-link','<a href="#case-indent-policy">'+marker+'</a>'+word,marker+word) +
             probe('literal-split','［＃<b>天付き</b>］'+word,marker+word) +
             probe('literal-quote',marker+word,marker+word,'skip',' class="npf_quote"') +
             probe('literal-optout',marker+word,marker+word,'skip',' class="nagame-preserve-paragraphs"') +
             probe('literal-style',marker+word,marker+word,'skip',' style="text-indent:0"'),
             'literal-marker'),
        case('prose','通常の段落', ''.join(p('prose-'+str(i+1), t) for i,t in enumerate(prose))),
        case('author-space','入力済みの全角空白', p('author-space-first','　'+prose[0])+p('author-space-second','　'+prose[1]),'author-space'),
        case('nbsp','入力済みの改行しない空白',p('nbsp-first','&nbsp;'+prose[0])+p('nbsp-second',prose[1]),'author-space'),
        case('inline','先頭がルビ・強調・リンク',p('inline-ruby','<ruby>茶室<rt>ちゃしつ</rt></ruby>（数寄屋）は単なる小家で、それ以外のものをてらうものではない。')+p('inline-em','<em>数寄屋の原義</em>は「好き家」である。')+p('inline-link','<a href="https://www.aozora.gr.jp/cards/000238/card1276.html">数寄屋</a>という語は「空き家」または「数奇家」の意味にもなる。')),
        case('opening','括弧から始まる段落',p('opening-quote','「好き家」である。')+p('opening-paren','（数寄屋）は単なる小家である。'),'opening-brackets'),
        case('inline-indent','HTMLの字下げ指定（二字下げ・天付き・指定なし）',p('inline-indent-two',prose[0],' style="text-indent:2em"')+p('inline-indent-zero',prose[1],' style="text-indent:0"')+p('inline-indent-after',prose[2]),'preserve-inline-style'),
        case('computed-indent','CSSで指定した字下げ',p('computed-indent-first',prose[0],' class="paragraph-preview-existing-css-indent"')+p('computed-indent-second',prose[1],' class="paragraph-preview-existing-css-indent"'),'preserve-computed-style'),
        case('alignment','中央・末尾・右揃え',p('align-center','数寄屋の原義は「好き家」である。',' style="text-align:center"')+p('align-end','茶室は単なる小家である。',' style="text-align:end"')+p('align-right','茶室は単なる小家である。',' style="text-align:right"'),'preserve-alignment'),
        case('poem-br','改行を含む詩',p('poem-br','春高樓の花の宴<br>めぐる盃影さして<br>千代の松が枝わけ出でし<br>むかしの光いまいづこ。'),'first-line-indent-with-breaks'),
        case('poem-p','詩を段落だけで記した場合',p('poem-p-first','春高樓の花の宴')+p('poem-p-second','めぐる盃影さして'),'ambiguous-without-markup'),
        case('poem-optout','旧投稿のクラスが残る場合',p('poem-optout-first','春高樓の花の宴',' class="nagame-preserve-paragraphs"')+p('poem-optout-second','めぐる盃影さして',' class="nagame-preserve-paragraphs"'),'explicit-optout'),
        case('chat','会話のブロック',p('chat-first','詩である、画である。',' class="npf_chat"')+p('chat-second','あるは音楽と彫刻である。',' class="npf_chat"'),'preserve-chat'),
        case('quote','引用のブロック','<blockquote>'+p('quote-first',prose[0])+p('quote-second',prose[1])+'</blockquote>'+p('npf-quote',prose[2],' class="npf_quote"'),'preserve-quotes'),
        case('list-heading','リストと見出しの後','<ul><li>'+p('list-first','茶の諸流')+'</li><li>'+p('list-second','茶室')+'</li></ul><h4>茶室</h4>'+p('heading-after',tea),'list-excluded-prose-included'),
        case('heading-levels','全階層の見出し', ''.join(p('before-h'+str(level),tea)+'<h'+str(level)+' id="probe-heading-h'+str(level)+'">第'+str(level)+'階層の見出し</h'+str(level)+'>'+p('after-h'+str(level),prose[1]) for level in range(1,7)), 'heading-before-wider-than-after'),
        case('empty','空の段落を挟む',p('empty-before',prose[0])+p('empty','')+p('empty-after',prose[1]),'preserve-structural-gap'),
        case('long','長い本文と改段', ''.join(p('long-'+str(i+1), t*4) for i,t in enumerate(prose))),
    ]
    body.append('<p class="source">素材：夏目漱石『草枕』第一章、岡倉覚三著・村岡博訳『茶の本』第四章、土井晩翠「荒城の月」。<a href="https://www.aozora.gr.jp/cards/000148/card776.html">草枕</a>／<a href="https://www.aozora.gr.jp/cards/000238/card1276.html">茶の本</a>。段落の分割・強調・見出しは比較用の指定で、原文の組版の再現ではありません。</p>')
    posts = []
    main = deepcopy(runtime.fixtures()[0])
    main.update({'Title':'段落の組み方','PostTitle':'段落の組み方','Body':runtime.Raw(''.join(body)),'PostID':'paragraph-main','Permalink':'#post-paragraph-main','TagsAsClasses':'','_tags':[]})
    posts.append(main)
    for kind in ['short','long']:
        post = deepcopy(next(f for f in runtime.fixtures() if f.get('_fixture_case')=='photo-caption-'+kind))
        content = p('caption-'+kind+'-first', tea if kind=='long' else '数寄屋の原義は「好き家」である。')
        content += p('caption-'+kind+'-second', prose[1] if kind=='long' else '茶室は単なる小家である。')
        if kind=='long': content += p('caption-long-third',prose[2])
        caption = '<div id="case-caption-'+kind+'" data-paragraph-case="caption-'+kind+'" class="paragraph-preview-scope">'+content+'</div>'
        records.append({'id':'caption-'+kind,'label':('短い横組み' if kind=='short' else '長い縦組み')+'画像説明','policy':('outside-reading' if kind=='short' else 'ordinary'),'text':runtime.plain(content)})
        post.update({'PostID':'paragraph-caption-'+kind,'Permalink':'#post-paragraph-caption-'+kind,'Caption':runtime.Raw(caption),'Title':'','PostTitle':'','TagsAsClasses':'','_tags':[],'SourceURL':'','SourceTitle':''})
        posts.append(post)
    post = deepcopy(next(f for f in runtime.fixtures() if f.get('Title')=='雨の日のリブログ'))
    reblogs=[]
    for i, name in enumerate(['first-reader','second-reader']):
        content=''.join(p('reblog-'+str(i+1)+'-'+str(j+1),t) for j,t in enumerate(prose))
        namecase='reblog-'+str(i+1)
        records.append({'id':namecase,'label':name+'の段落','policy':'ordinary-with-speaker-gap','text':runtime.plain(content)})
        reblogs.append({'Username':name,'Permalink':'https://example.com/'+name,'Body':runtime.Raw('<div id="case-'+namecase+'" data-paragraph-case="'+namecase+'" class="paragraph-preview-scope">'+content+'</div>'),'_blocks':{'isactive':True,'isdeactivated':False,'haspermalink':True,'isoriginalentry':i==0}})
    post.update({'PostID':'paragraph-reblog','Permalink':'#post-paragraph-reblog','Title':'リブログの段落','PostTitle':'リブログの段落','Body':runtime.Raw(''),'_reblogs':reblogs,'TagsAsClasses':'','_tags':[]})
    posts.append(post)
    post = deepcopy(runtime.fixtures()[0])
    following = '<section id="case-media-heading" data-paragraph-case="media-heading"><h3 id="probe-media-heading">草枕</h3>'+p('media-after',prose[1])+'</section>'
    image = runtime.npf_photo(runtime.graphic(width=100,height=500),100,500,'見出し前後の配置確認用の縦長図形')
    post.update({'PostID':'paragraph-media-heading','Permalink':'#post-paragraph-media-heading','Title':'','PostTitle':'','Body':runtime.Raw(p('media-before',tea)+runtime.npf_row(image)+following),'TagsAsClasses':'','_tags':[]})
    records.append({'id':'media-heading','label':'図版の後の見出し','policy':'leading-only-while-separate','text':runtime.plain(following)})
    posts.append(post)
    return records, posts


def controls(runtime,font):
    nav=[]
    for name,filename in PAGES.items():
        label=escape(runtime.FONT_LABELS[name])
        nav.append('<span aria-current="page">'+label+'</span>' if name==font else '<a data-font-link href="'+filename+'">'+label+'</a>')
    return ('<aside class="paragraph-audit shell"><h1>長雨：段落の字下げと空き</h1>'
        '<label for="paragraph-select">段落の組み方<select id="paragraph-select"><option value="current">採用前の段落書式</option><option value="book" selected>一字下げ・段落間の追加アキなし</option></select></label>'
        '<nav aria-label="フォントの比較">'+''.join(nav)+'</nav><p><output id="paragraph-status" aria-live="polite"></output></p>'
        '<p>段落内の改行は、初行の字下げに影響しません。先頭に全角で「［＃天付き］」と記し、空白なしで本文を続けると、その段落が天付きになります。入力済みの全角空白や字下げ指定、会話・引用・リスト・短い横組み説明は保ちます。</p>'
        '<p>投稿画面に <code>［＃天付き］春雨</code> と記すと、長雨では「春」が行頭に来ます。HTMLの編集は不要です。</p>'
        '<p><a href="#case-small-alignment">小さい文字の段落</a>は通常、下付きです。天付きにするには、先頭の指定を含めて段落全体を小さい文字にします。<a href="#case-linked-flush">リンクの範囲と天付き</a>も確認できます。</p>'
        '<p>HTMLの指定は旧投稿との互換性を確かめるための例です。「ここに詩人」の段落には <code>text-indent:0</code> を指定しました。新規投稿では、独自のクラスやスタイルが保存時に消える場合があります。<a href="cases.json">比較条件</a></p></aside>')


def build(source_root,output_dir,selected_font='Seiji'):
    runtime=load_runtime(source_root)
    template=(source_root/'nagame-theme.html').read_text(encoding='utf-8')
    settings=runtime.MetaSettings();settings.feed(template);stacks=runtime.font_stacks(settings)
    sample_cases,posts=samples(runtime)
    probe_ids=re.findall(r'\bid="(probe-[^"]+)"', ''.join(str(p.get(k,'')) for p in posts for k in ['Body','Caption'])+''.join(str(e['Body']) for post in posts for e in post.get('_reblogs',[])))
    assert len(probe_ids)==len(set(probe_ids))
    output_dir.mkdir(parents=True,exist_ok=True);nodes=runtime.parse(template)
    for font,filename in PAGES.items():
        context=dict(settings.defaults)
        context.update({'select:Font':runtime.Raw(stacks[font]),'select:LineLength':'26rem','select:Color mode':'light','if:InkBleed':'0','if:Ink bleed':'0','Title':'長雨','Name':runtime.BLOG_NAME,'Description':runtime.Raw('<p>本文の段落、図注、引用、詩と会話を比較します。</p>'),'MetaDescription':'長雨の段落の字下げと間隔を比べる見本。','Favicon':runtime.graphic(),'PortraitURL-64':runtime.graphic(width=64,height=64),'PortraitURL-96':runtime.graphic(width=96,height=96),'AvatarShape':'circle','RSS':'#rss','BlogURL':'index.html','BlogLanguage':'ja','CopyrightYears':'2014–2026','CustomCSS':runtime.Raw(''),'SearchQuery':'','_posts':posts,'_pages':[],'_blocks':{'showtitle':True,'showdescription':True,'showavatar':True,'indexpage':True,'permalinkpage':False,'pagination':False,'permalinkpagination':False,'daypagination':False,'daypage':False,'postsummary':False,'searchpage':False,'nosearchresults':False,'tagpage':False,'haspages':False,'askenabled':False,'submissionsenabled':False}})
        page=runtime.render(nodes,context)
        if runtime.BLOCK.search(page) or runtime.VARIABLE.search(page):raise ValueError('Unexpanded theme token')
        for case in sample_cases:
            if page.count('data-paragraph-case="'+case['id']+'"')!=1:raise ValueError('Missing or duplicated case: '+case['id'])
        for probe in probe_ids:
            if page.count('id="'+probe+'"')!=1:raise ValueError('Missing or duplicated probe: '+probe)
        storage='nagame-paragraph-preview-'+font;page=page.replace('nagame-color-mode',storage)
        reset='<script>try{localStorage.removeItem('+json.dumps(storage)+')}catch(_){}</script>'
        page=page.replace('<head>','<head>'+HEAD_SCRIPT,1).replace('<script>',reset+'<script>',1)
        page=page.replace('</head>','<style>'+runtime.NPF_DEFAULT_CSS+'</style><style>'+CSS+'</style></head>',1)
        page=page.replace('<nav class="site-nav shell"',controls(runtime,font)+'<nav class="site-nav shell"',1)
        page=page.replace('</body>',SCRIPT+'</body>')
        page=page.replace('<body ','<body data-paragraph-font="'+font+'" ',1)
        (output_dir/filename).write_text(page,encoding='utf-8')
        if font==selected_font:(output_dir/'index.html').write_text(page,encoding='utf-8')
    manifest={'theme':'nagame-theme.html','default_font':selected_font,'pages':PAGES,'modes':list(MODES),'default_mode':'book','post_ids':[p['PostID'] for p in posts],'cases':sample_cases,'probe_ids':probe_ids,'production_classification_before_initial_layout':True,'production_source_unchanged':False,'mode_switch':'query navigation; initial layout rebuilt','display_notation':['［＃天付き］','｜親文字《よみ》'],'preview_has_save_action':False,'indent':'1em for ordinary prose with or without br, except authored spaces or explicit flush starts','gap':'0 only between adjacent eligible p elements','manual_space':'U+3000 or NBSP retained; no extra text indent','ambiguous_poem':'p-only verse cannot be detected from length; explicit optout shown'}
    (output_dir/'cases.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'PASS: four font pages + selected index; {len(sample_cases)} cases; {len(probe_ids)} probes; browser checks in the preview')
    print(output_dir/'index.html')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-root',type=Path,default=ROOT)
    p.add_argument('--output-dir',type=Path,default=ROOT/'preview/paragraph')
    p.add_argument('--font',choices=tuple(PAGES),default='Seiji')
    a=p.parse_args();build(a.source_root.resolve(),a.output_dir.resolve(),a.font)


if __name__=='__main__':main()

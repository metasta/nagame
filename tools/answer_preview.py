#!/usr/bin/env python3
"""Compare answer post typography using Nagame's actual theme and local fixtures."""
from __future__ import annotations
import argparse
from html import escape
import json
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parent.parent
ADOPTED_MARKER = 'Adopted typography: audio, answers and NPF.'
BLOG = 'https://nagame-theme.tumblr.com'
PUBLIC = BLOG + '/post/835051741221453824'
UI_CSS = '''
.answer-audit { margin:0 auto 1rem; padding:1rem 0; border-bottom:1px solid var(--rule); font:.8125rem/1.7 var(--font-ui); color:var(--muted); writing-mode:horizontal-tb; }
.answer-audit h2 { margin:0 0 .5rem; font:600 .875rem/1.6 var(--font-ui); color:var(--ink); }
.answer-audit nav { display:flex; flex-wrap:wrap; gap:.4rem; margin:.5rem 0; }
.answer-audit nav a { display:block; padding:.25rem .6rem; border:1px solid var(--rule); border-radius:3px; color:inherit; text-decoration:none; }
.answer-audit nav a[aria-current] { border-color:var(--ink); color:var(--ink); background:color-mix(in srgb,var(--ink) 5%,var(--paper)); }
.answer-audit p { margin:.5rem 0 0; }
@media print { .answer-audit { display:none; } }
'''
IDENTITY = '''<script>
window.answerAuditNodes = [...document.querySelectorAll('.post-content p, .post-content a, .post-content blockquote, .post-content img, .post-content figure')];
window.answerAuditText = document.querySelector('.post-content').textContent.replace(/\\s+/g, '');
</script>'''


def template_for(template: str, mode: str, fixtures: Path, source_root: Path = ROOT) -> str:
    if ADOPTED_MARKER in template:
        if mode == 'current':
            baseline = source_root / 'tools/fixtures/adopted-baseline.html'
            if not baseline.is_file():
                raise FileNotFoundError('Adopted theme comparison requires the pre-adoption baseline: ' + str(baseline))
            previous = baseline.read_text(encoding='utf-8')
            if ADOPTED_MARKER in previous:
                raise ValueError('The pre-adoption baseline contains the adoption marker: ' + str(baseline))
            return previous
        return template
    if mode == 'current':
        return template
    pattern = re.compile(r'          \{block:Answer\}.*?          \{/block:Answer\}', re.S)
    if len(pattern.findall(template)) != 1:
        raise ValueError('Answer block has changed')
    template = pattern.sub(lambda _: (fixtures / 'answer.html').read_text().rstrip(), template, count=1)
    template = template.replace('</style>', (fixtures / 'prototype.css').read_text() + '\n</style>', 1)
    image_anchor = '  // Keep adjacent image rows together, without crossing an intervening paragraph.'
    if template.count(image_anchor) != 1:
        raise ValueError('Image row preparation boundary has changed')
    template = template.replace(image_anchor, (fixtures / 'images.js').read_text() + image_anchor, 1)
    hidden_anchor = '      const element = node.nodeType === Node.ELEMENT_NODE;'
    if template.count(hidden_anchor) != 1:
        raise ValueError('Text node preparation boundary has changed')
    template = template.replace(hidden_anchor, hidden_anchor + '\n      if (element && node.matches(\'.answer-replies[hidden]\')) return;', 1)
    visible_anchor = '      if (!run.some(node => node.nodeType === Node.ELEMENT_NODE || node.textContent.trim())) {'
    if template.count(visible_anchor) != 1:
        raise ValueError('Visible text run boundary has changed')
    template = template.replace(visible_anchor, '      if (!run.some(node => node.nodeType === Node.ELEMENT_NODE ? !node.matches(\'.answer-person[hidden]\') : node.textContent.trim())) {', 1)
    anchor = '  const shortCaptions = [];'
    if template.count(anchor) != 1:
        raise ValueError('Caption preparation boundary has changed')
    return template.replace(anchor, (fixtures / 'prepare.js').read_text() + anchor, 1)


def insert_identity_check(page: str) -> str:
    scripts = [match for match in re.finditer(r'<script\b[^>]*>.*?</script\s*>', page, re.I | re.S)
               if 'function prepare(container)' in match.group()]
    if len(scripts) != 1:
        raise ValueError('Main script boundary changed')
    position = scripts[0].start()
    return page[:position] + IDENTITY + '\n' + page[position:]


def build(root: Path, fixtures: Path, output: Path) -> None:
    sys.path.insert(0, str(root / 'tools'))
    import preview
    from figure_flow_preview import DESCRIPTION
    cases = json.loads((fixtures / 'cases.json').read_text())
    if isinstance(cases, dict):
        cases = cases['cases']
    theme = (root / 'nagame-theme.html').read_text()
    adopted = ADOPTED_MARKER in theme
    templates = {mode: template_for(theme, mode, fixtures, root).replace(
        'https://metasta.github.io/back-in-type-continued/assets/fonts/AsebiMincho2-Light.woff2',
        'assets/AsebiMincho2-Light.woff2') for mode in ('proposed', 'current')}
    for mode, directory in [('proposed',''),('current','current')]:
        settings = preview.MetaSettings(); settings.feed(templates[mode])
        context = dict(settings.defaults)
        context.update({
            'select:Font':preview.Raw(next(value for title,value in settings.fonts if title=='Asebi2')),
            'select:LineLength':'26rem','if:InkBleed':'0','if:Ink bleed':'0',
            'Title':'長雨','Name':'nagame-theme','Description':DESCRIPTION,
            'MetaDescription':'長雨：質問への回答の表示見本。','Favicon':'assets/avatar.svg',
            'PortraitURL-96':'assets/avatar.svg','AvatarShape':'circle','RSS':BLOG+'/rss',
            'BlogURL':'./index.html','BlogLanguage':'ja','CopyrightYears':'2014–2026',
            'CustomCSS':preview.Raw(''),'SearchQuery':'','_pages':[],
            'PreviousPost':'','NextPost':'','PostSummary':'質問への回答',
            '_blocks':{'showtitle':True,'showdescription':True,'description':True,'showavatar':True,'indexpage':False,'permalinkpage':True,'postsummary':True,'permalinkpagination':False},
        })
        destination=output/directory; assets=destination/'assets'; assets.mkdir(parents=True,exist_ok=True)
        for source in (root/'tools/fixtures/figure-flow/assets').iterdir():
            if source.is_file() and (source.name in {'avatar.svg','hiroshige-jp263.jpg','hiroshige-jp1293.jpg'} or source.suffix.lower() in {'.woff2','.txt','.md','.json'}):
                shutil.copy2(source,assets/source.name)
        for source in (fixtures/'assets').glob('*'):
            if source.is_file():shutil.copy2(source,assets/source.name)
        shutil.copy2(root/'LICENSE.txt',destination/'LICENSE.txt')
        shutil.copy2(fixtures/'README.txt',destination/'README.txt')
        nodes=preview.parse(templates[mode])
        for number,case in enumerate(cases,1):
            filename='index.html' if case['id']=='index' else case['id']+'.html'
            post=dict(preview.fixtures()[0])
            post.update({
                '_type':'answer','PostType':'answer','Title':'','PostTitle':'質問への回答','PostSummary':'質問への回答','TagsAsClasses':'',
                'PostID':'835051741221453824' if case['id']=='index' else 'answer-'+case['id'],
                'Permalink':PUBLIC if case['id']=='index' else filename,'RelativePermalink':PUBLIC if case['id']=='index' else filename,
                'Body':preview.Raw(''),'Caption':preview.Raw(''),'Asker':preview.Raw(case['Asker']),
                'Question':preview.Raw(case['Question']),'Answerer':preview.Raw(case.get('Answerer','')),
                'Answer':preview.Raw(case.get('Answer','')),'Replies':preview.Raw(case.get('Replies','')),
                'Year':'2026','MonthNumber':'12','MonthNumberWithZero':'12','DayOfMonth':'4','DayOfMonthWithZero':'04',
                'ReplyCount':'0','ReblogCount':'0','LikeCount':'0','NoteCount':'0','NoteCountWithLabel':'0件のリアクション',
                '_tags':[{'Tag':tag,'TagURL':BLOG+'/tagged/'+preview.quote(tag)} for tag in ['茶の本','茶室','回答','長雨']],
                '_blocks':{'date':True,'notreblog':True,'rebloggedfrom':False,'postnotes':False},
            })
            page=preview.render(nodes,{**context,'_posts':[post]})
            page=page.replace('<body','<body data-answer-audit="'+case['id']+'" data-answer-mode="'+mode+'"',1)
            page=page.replace('</head>','<style>'+preview.NPF_DEFAULT_CSS+'</style><style>'+UI_CSS+'</style></head>')
            case_links=''.join('<a href="'+('index.html' if item['id']=='index' else item['id']+'.html')+'"'+(' aria-current="page"' if item['id']==case['id'] else '')+'>'+escape(item['label'])+'</a>' for item in cases)
            prefix='../' if mode=='current' else ''
            proposed_label = '採用後の本体' if adopted else '人物名と役割を整理'
            current_label = '採用前' if adopted else '変更前'
            mode_links='<a href="'+prefix+filename+'"'+(' aria-current="page"' if mode=='proposed' else '')+'>'+proposed_label+'</a><a href="'+prefix+'current/'+filename+'"'+(' aria-current="page"' if mode=='current' else '')+'>'+current_label+'</a>'
            comparison = '採用後の本体と採用前に保存したテーマを比較しています。採用後の表示に試作のCSS・JSは追加していません。' if adopted else ''
            panel='<aside class="answer-audit shell"><h2>質問への回答：'+escape(case['label'])+'</h2><nav aria-label="組み方を選ぶ">'+mode_links+'</nav><nav aria-label="回答の見本を選ぶ">'+case_links+'</nav><p>'+escape(case['description'])+'</p><p>'+comparison+'ローカルの見本です。この生成では公開投稿・テーマ・質問受付の設定を変更しません。記名の見本以外は、既存の引用と素材を使った表示試験です。</p></aside>'
            page=page.replace('<nav class="site-nav shell"',panel+'\n<nav class="site-nav shell"',1)
            page=page.replace('href="/"','href="'+BLOG+'/"').replace('action="/search"','action="'+BLOG+'/search"').replace('href="/archive"','href="'+BLOG+'/archive"')
            page=re.sub(r'href="(/day/[^\"]*)"',lambda m:'href="'+BLOG+m[1]+'"',page)
            page=insert_identity_check(page)
            audit = '<script>function answerAuditCheck(){const p=document.querySelector(".post-content");p.dataset.nodesRetained=String(window.answerAuditNodes.every(e=>e.isConnected));p.dataset.textRetained=String(p.textContent.replace(/\\s+/g, "")===window.answerAuditText);}requestAnimationFrame(answerAuditCheck);addEventListener("resize",()=>requestAnimationFrame(answerAuditCheck));</script>'
            page=page.replace('</body>',audit+'</body>')
            (destination/filename).write_text(page)
    print(f'{len(cases)*2} pages: {output}')


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root',type=Path,default=ROOT)
    parser.add_argument('--fixtures',type=Path)
    parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args()
    build(args.source_root.resolve(),args.fixtures or args.source_root/'tools/fixtures/answer-ui',args.output_dir)
if __name__=='__main__':main()

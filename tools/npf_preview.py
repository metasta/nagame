#!/usr/bin/env python3
"""Compare NPF prose typography using Nagame's actual template and local fixtures."""
from __future__ import annotations
import argparse
from html import escape
import json
from pathlib import Path
import re
import shutil
import sys

ROOT=Path(__file__).resolve().parent.parent
ADOPTED_MARKER='Adopted typography: audio, answers and NPF.'
BLOG='https://nagame-theme.tumblr.com'
PANEL_CSS='''
.npf-audit { margin:0 auto 1rem; padding:1rem 0; border-bottom:1px solid var(--rule); font:.8125rem/1.7 var(--font-ui); color:var(--muted); writing-mode:horizontal-tb; }
.npf-audit h2 { margin:0 0 .5rem; font:600 .875rem/1.6 var(--font-ui); color:var(--ink); }
.npf-audit nav { display:flex; flex-wrap:wrap; gap:.4rem; margin:.5rem 0; }
.npf-audit nav a { display:block; padding:.25rem .6rem; border:1px solid var(--rule); border-radius:3px; color:inherit; text-decoration:none; }
.npf-audit nav a[aria-current] { border-color:var(--ink); color:var(--ink); background:color-mix(in srgb,var(--ink) 5%,var(--paper)); }
.npf-audit p { margin:.5rem 0; }
@media print { .npf-audit { display:none; } }
'''
BEFORE='''<script>
window.npfAuditNodes=[...document.querySelectorAll('.post-reading p,.post-reading a,.post-reading blockquote,.post-reading li,.post-reading ul,.post-reading ol,.post-reading h1,.post-reading h2,.post-reading img,.post-reading figure,.post-reading ruby,.post-reading rt,.post-reading br,.post-reading strong,.post-reading em')];
const npfAuditExpected=document.querySelector('.post-reading').cloneNode(true);
if(document.body.dataset.npfMode==='proposed')npfAuditExpected.querySelectorAll('a.read_more').forEach(a=>{a.textContent='\\u3055\\u3089\\u306b\\u8868\\u793a';});
window.npfAuditText=npfAuditExpected.textContent.replace(/\\s+/g,'');
</script>'''
AFTER='''<script>
function npfAuditCheck(){const p=document.querySelector('.post-content');p.dataset.nodesRetained=String(window.npfAuditNodes.every(e=>e.isConnected));p.dataset.textRetained=String(document.querySelector('.post-reading').textContent.replace(/\\s+/g,'')===window.npfAuditText);}
requestAnimationFrame(npfAuditCheck);addEventListener('resize',()=>requestAnimationFrame(npfAuditCheck));
</script>'''


def design(template:str,fixtures:Path,mode:str,source_root:Path=ROOT)->str:
    if ADOPTED_MARKER in template:
        if mode=='current':
            baseline=source_root/'tools/fixtures/adopted-baseline.html'
            if not baseline.is_file():
                raise FileNotFoundError('Adopted theme comparison requires the pre-adoption baseline: '+str(baseline))
            previous=baseline.read_text(encoding='utf-8')
            if ADOPTED_MARKER in previous:
                raise ValueError('The pre-adoption baseline contains the adoption marker: '+str(baseline))
            return previous
        return template
    if mode=='current':return template
    template=template.replace('</style>',(fixtures/'prototype.css').read_text()+'\n</style>',1)
    # Horizontal short-caption paragraph spacing must not indent vertical captions.
    template=template.replace('.post-caption p + p { margin-top: .6em; }',
                              '.post-caption:not(.is-body) p + p { margin-top: .6em; }',1)
    anchor='  function prepare(container) {'
    if template.count(anchor)!=1:raise ValueError('prepare() changed')
    template=template.replace(anchor,(fixtures/'prepare.js').read_text()+anchor,1)
    anchor="      flow.className = 'text-flow';"
    if template.count(anchor)!=1:raise ValueError('text flow creation changed')
    template=template.replace(anchor,anchor+"\n      if (npfReadMoreOnly(run)) flow.classList.add('read-more-flow');",1)
    return template


def insert_identity_check(page:str)->str:
    scripts=[match for match in re.finditer(r'<script\b[^>]*>.*?</script\s*>',page,re.I|re.S)
             if 'function prepare(container)' in match.group()]
    if len(scripts)!=1:raise ValueError('Theme script boundary changed')
    position=scripts[0].start()
    return page[:position]+BEFORE+'\n'+page[position:]


def build(root:Path,fixtures:Path,output:Path)->None:
    sys.path.insert(0,str(root/'tools'))
    import preview
    from figure_flow_preview import DESCRIPTION
    cases=json.loads((fixtures/'cases.json').read_text())
    template=(root/'nagame-theme.html').read_text()
    adopted=ADOPTED_MARKER in template
    templates={mode:design(template,fixtures,mode,root).replace(
        'https://metasta.github.io/back-in-type-continued/assets/fonts/AsebiMincho2-Light.woff2',
        'assets/AsebiMincho2-Light.woff2') for mode in ('proposed','current')}
    defaults=preview.NPF_DEFAULT_CSS
    for mode,directory in [('proposed',''),('current','current')]:
        settings=preview.MetaSettings();settings.feed(templates[mode])
        context=dict(settings.defaults)
        context.update({'select:Font':preview.Raw(next(v for t,v in settings.fonts if t=='Asebi2')),'select:LineLength':'26rem','if:InkBleed':'0','if:Ink bleed':'0',
            'Title':'長雨','Name':'nagame-theme','Description':DESCRIPTION,'MetaDescription':'長雨：NPF複合投稿の見出し・引用・会話・リスト・続きを読むの表示見本。',
            'Favicon':'assets/avatar.svg','PortraitURL-96':'assets/avatar.svg','AvatarShape':'circle','RSS':BLOG+'/rss','BlogURL':'./index.html','BlogLanguage':'ja','CopyrightYears':'2014–2026',
            'CustomCSS':preview.Raw(''),'SearchQuery':'','_pages':[],'PreviousPost':'','NextPost':'',
            '_blocks':{'showtitle':True,'showdescription':True,'description':True,'showavatar':True,'postsummary':True,'permalinkpagination':False,'pagination':False}})
        dest=output/directory;dest.mkdir(parents=True,exist_ok=True)
        shutil.copytree(root/'tools/fixtures/figure-flow/assets',dest/'assets',dirs_exist_ok=True)
        shutil.copy2(root/'LICENSE.txt',dest/'LICENSE.txt');shutil.copy2(fixtures/'README.txt',dest/'README.txt')
        nodes=preview.parse(templates[mode])
        for case in cases:
            filename='index.html' if case['id']=='index' else case['id']+'.html'
            index=bool(case.get('is_index',False))
            post=dict(preview.fixtures()[0]);post.update({'_type':case.get('post_type','text'),'PostType':case.get('post_type','text'),'Title':'','PostID':'npf-'+case['id'],'PostTitle':'NPF複合投稿','PostSummary':'NPF複合投稿','TagsAsClasses':'',
              'Permalink':case.get('more_href',filename),'RelativePermalink':case.get('more_href',filename),'Body':preview.Raw(case['Body']),'Caption':preview.Raw(case.get('Caption','')),
              'ReplyCount':'0','ReblogCount':'0','LikeCount':'0','NoteCount':'0','NoteCountWithLabel':'0件のリアクション',
              'Year':'2026','MonthNumber':'12','MonthNumberWithZero':'12','DayOfMonth':'5','DayOfMonthWithZero':'05',
              '_tags':[{'Tag':tag,'TagURL':BLOG+'/tagged/'+preview.quote(tag)} for tag in ['NPF混合投稿','長雨']],
              '_blocks':{'date':True,'notreblog':True,'rebloggedfrom':False,'postnotes':False,'npf':True}})
            if case.get('post_type')=='photo':
                post.update({'PhotoURL-1280':'assets/hiroshige-jp1293.jpg','PhotoWidth-1280':'3325','PhotoHeight-1280':'2302',
                  'PhotoAlt':'参考図版：歌川広重 Hibiscus Mutabilis and Jay',
                  'LinkOpenTag':preview.Raw('<a href="assets/hiroshige-jp1293.jpg">'),'LinkCloseTag':preview.Raw('</a>')})
            page=preview.render(nodes,{**context,'_posts':[post],'PostSummary':'NPF複合投稿','_blocks':{**context['_blocks'],'indexpage':index,'permalinkpage':not index}})
            page=page.replace('<body','<body data-npf-audit="'+case['id']+'" data-npf-mode="'+mode+'"',1)
            page=page.replace('</head>','<style id="tumblr-npf-defaults">'+defaults+'</style><style>'+PANEL_CSS+'</style></head>')
            prefix='../' if mode=='current' else ''
            proposed_label='採用後の本体' if adopted else '和文の組み方を揃える'
            current_label='採用前' if adopted else '変更前'
            modes='<a href="'+prefix+filename+'"'+(' aria-current="page"' if mode=='proposed' else '')+'>'+proposed_label+'</a><a href="'+prefix+'current/'+filename+'"'+(' aria-current="page"' if mode=='current' else '')+'>'+current_label+'</a>'
            links=''.join('<a href="'+('index.html' if c['id']=='index' else c['id']+'.html')+'"'+(' aria-current="page"' if c['id']==case['id'] else '')+'>'+escape(c['label'])+'</a>' for c in cases)
            comparison='採用後の本体と採用前に保存したテーマを比較しています。採用後の表示に試作のCSS・JSは追加していません。' if adopted else ''
            panel='<aside class="npf-audit shell"><h2>NPF複合投稿：'+escape(case['label'])+'</h2><nav aria-label="組み方を選ぶ">'+modes+'</nav><nav aria-label="NPFの見本を選ぶ">'+links+'</nav><p>'+escape(case['description'])+'</p><p>'+comparison+'ローカルの表示見本です。この生成では公開投稿とテーマを変更しません。既存の青空文庫・参考図版を組み合わせた、検証用の再構成です。素材の出典・権利は本文とREADME.txt、assets内に記載しています。</p></aside>'
            page=page.replace('<nav class="site-nav shell"',panel+'\n<nav class="site-nav shell"',1)
            page=page.replace('href="/"','href="'+BLOG+'/"').replace('action="/search"','action="'+BLOG+'/search"').replace('href="/archive"','href="'+BLOG+'/archive"')
            page=re.sub(r'href="(/day/[^\"]*)"',lambda m:'href="'+BLOG+m[1]+'"',page)
            page=insert_identity_check(page).replace('</body>',AFTER+'</body>')
            (dest/filename).write_text(page)
    print(f'{len(cases)*2} pages: {output}')


def main()->None:
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--source-root',type=Path,default=ROOT);parser.add_argument('--fixtures',type=Path);parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args();build(args.source_root.resolve(),args.fixtures or args.source_root/'tools/fixtures/npf-prose',args.output_dir)
if __name__=='__main__':main()

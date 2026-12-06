#!/usr/bin/env python3
"""Compare Nagame polls as figures and as ordinary vertical prose."""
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
_baseline_spec = importlib.util.spec_from_file_location('nagame_poll_baseline', Path(__file__).resolve().with_name('poll_baseline.py'))
_baseline = importlib.util.module_from_spec(_baseline_spec)
_baseline_spec.loader.exec_module(_baseline)
BLOG = 'https://nagame-theme.tumblr.com'
DESTINATION = 'https://www.tumblr.com/nagame-theme/835051732886290432'
PANEL_CSS = '''
.poll-audit {margin:0 auto 1rem;padding:1rem 0;border-bottom:1px solid var(--rule);font:.8125rem/1.7 var(--font-ui);color:var(--muted);writing-mode:horizontal-tb}
.poll-audit h2{margin:0 0 .5rem;font:600 .875rem/1.6 var(--font-ui);color:var(--ink)}
.poll-audit nav{display:flex;flex-wrap:wrap;gap:.4rem;margin:.5rem 0}
.poll-audit nav a{padding:.25rem .6rem;border:1px solid var(--rule);border-radius:3px;color:inherit;text-decoration:none}
.poll-audit nav a[aria-current]{border-color:var(--ink);color:var(--ink);background:color-mix(in srgb,var(--ink) 5%,var(--paper))}
.poll-audit p{margin:.5rem 0}
.poll-audit{position:relative}
@media print{.poll-audit{display:none}}
'''
BEFORE = '''<script>
window.pollCaptionInput=[...document.querySelectorAll('.poll-description')].map(node=>({node,text:node.textContent,children:[...node.querySelectorAll('*')],links:[...node.querySelectorAll('a')].map(a=>[a,a.getAttribute('href')])}));
window.pollAuditInput=[...document.querySelectorAll('.poll-post')].map(poll=>({
  poll, question:poll.querySelector('.poll-question'),
  text:poll.querySelector('.poll-question')?.textContent,
  links:[...poll.querySelectorAll('a')].map(node=>({node,href:node.getAttribute('href'),text:node.textContent})),
  descriptor:poll.getAttribute('data-npf')
}));
</script>'''
AFTER = '''<script>
function checkPollAudit(){
  const values=window.pollAuditInput.map(input=>({
    nodesRetained:input.poll.isConnected&&input.question.isConnected&&input.links.every(item=>item.node.isConnected),
    choicesRetained:input.links.filter(item=>item.node.matches('.poll-row')).every(item=>item.node.textContent===item.text&&item.node.getAttribute('href')===item.href),
    destinationRetained:input.links.every(item=>item.node.getAttribute('href')===item.href),
    questionRetained:input.question.textContent===input.text,
    descriptorRetained:input.poll.getAttribute('data-npf')===input.descriptor
  }));
  Object.keys(values[0]).forEach(key=>{document.body.dataset[key]=String(values.every(value=>value[key]));});
  document.body.dataset.captionsRetained=String(window.pollCaptionInput.every(input=>input.node.isConnected&&input.node.textContent===input.text&&input.children.every(node=>node.isConnected)&&input.links.every(([a,href])=>a.getAttribute('href')===href)));
  requestAnimationFrame(()=>requestAnimationFrame(()=>{document.body.dataset.pollReady=String(innerWidth);}));
}
if(document.fonts)document.fonts.ready.then(checkPollAudit);else checkPollAudit();
addEventListener('resize',checkPollAudit);
</script>'''

def design(theme: str, fixtures: Path, mode: str, root: Path | None = None) -> str:
    theme = _baseline.comparison_baseline(theme, root if root is not None else ROOT)
    spec = importlib.util.spec_from_file_location('nagame_poll_layout', fixtures / 'template.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.transform(theme, mode)

def filename(case: dict) -> str:
    return 'index.html' if case['id'] == 'index' else case['id'] + '.html'

def poll_html(case: dict) -> str:
    descriptor = {'type':'poll', 'client_id':'local-'+case['id'], 'question':case['question'],
                  'answers':[{'client_id':str(i),'answer_text':text} for i,text in enumerate(case['answers'])],
                  'settings':{'multiple_choice':False,'close_status':'closed-after','expire_after':86400,'source':'tumblr'}}
    attrs = ' data-npf="'+escape(json.dumps(descriptor,ensure_ascii=False),quote=True)+'"' if case.get('descriptor',True) else ''
    html = '<div class="poll-post"'+attrs+'><p class="poll-question">'+escape(case['question'])+'</p>'
    for text in case['answers']:
        html += '<a class="poll-row" href="'+DESTINATION+'" rel="nofollow" target="_blank"><p>'+escape(text)+'</p></a>'
    if case.get('result_link',True):
        html += '<a class="poll-see-results" href="'+DESTINATION+'" rel="nofollow" target="_blank">See Results</a>'
    return '<section class="poll-unit">'+html+'</div>'+('<div class="poll-description">'+case['after']+'</div>' if case.get('after') else '')+'</section>'

def build(root: Path, fixtures: Path, output: Path) -> None:
    sys.path.insert(0,str(root/'tools'))
    import preview
    from figure_flow_preview import DESCRIPTION
    cases=json.loads((fixtures/'cases.json').read_text())
    theme=(root/'nagame-theme.html').read_text()
    for mode,directory in [('figure',''),('text','text')]:
        template=design(theme,fixtures,mode,root).replace('https://metasta.github.io/back-in-type-continued/assets/fonts/AsebiMincho2-Light.woff2','assets/AsebiMincho2-Light.woff2')
        settings=preview.MetaSettings();settings.feed(template)
        context=dict(settings.defaults)
        context.update({'select:Font':preview.Raw(next(v for t,v in settings.fonts if t=='Asebi2')),'select:LineLength':'26rem','if:InkBleed':'0','if:Ink bleed':'0',
          'Title':'長雨','Name':'nagame-theme','Description':DESCRIPTION,'MetaDescription':'長雨：投票の表示見本。','Favicon':'assets/avatar.svg','PortraitURL-96':'assets/avatar.svg','AvatarShape':'circle','RSS':BLOG+'/rss','BlogURL':'./index.html','BlogLanguage':'ja','CopyrightYears':'2014–2026','CustomCSS':preview.Raw(''),'SearchQuery':'','_pages':[],'PreviousPost':'','NextPost':'',
          '_blocks':{'showtitle':True,'showdescription':True,'description':True,'showavatar':True,'postsummary':True,'permalinkpagination':False,'pagination':False,'indexpage':False,'permalinkpage':True}})
        dest=output/directory;dest.mkdir(parents=True,exist_ok=True)
        shutil.copytree(root/'tools/fixtures/figure-flow/assets',dest/'assets',dirs_exist_ok=True)
        shutil.copy2(root/'LICENSE.txt',dest/'LICENSE.txt');shutil.copy2(fixtures/'README.txt',dest/'README.txt')
        nodes=preview.parse(template)
        for case in cases:
            post=deepcopy(preview.fixtures()[0]);post.update({'_type':'text','PostType':'text','Title':'','Body':preview.Raw(case.get('before','')+''.join(poll_html(poll) for poll in case.get('polls',[case]))+case.get('following','')),'Caption':preview.Raw(''),'PostID':'poll-'+case['id'],'PostTitle':'投票の表示見本','PostSummary':'投票の表示見本','TagsAsClasses':'','Permalink':filename(case),'RelativePermalink':filename(case),'ReplyCount':'0','ReblogCount':'0','LikeCount':'0','NoteCount':'0','NoteCountWithLabel':'0件のリアクション','Year':'2026','MonthNumber':'12','MonthNumberWithZero':'12','DayOfMonth':'5','DayOfMonthWithZero':'05','_tags':[{'Tag':'投票','TagURL':BLOG+'/tagged/'+preview.quote('投票')}], '_blocks':{'date':True,'notreblog':True,'rebloggedfrom':False,'postnotes':False,'npf':True}})
            page=preview.render(nodes,{**context,'_posts':[post],'PostSummary':'投票の表示見本'})
            page=page.replace('<body','<body data-poll-case="'+case['id']+'" data-poll-mode="'+mode+'"',1)
            page=page.replace('</head>','<style id="tumblr-npf-defaults">'+preview.NPF_DEFAULT_CSS+'</style><style>'+PANEL_CSS+'</style></head>')
            prefix='../' if mode=='text' else ''
            modes=''.join('<a href="'+prefix+folder+filename(case)+'"'+(' aria-current="page"' if mode==key else '')+'>'+label+'</a>' for key,folder,label in [('figure','','図版として組む'),('text','text/','本文として組む')])
            links=''.join('<a href="'+filename(item)+'"'+(' aria-current="page"' if case['id']==item['id'] else '')+'>'+escape(item['label'])+'</a>' for item in cases)
            panel='<aside class="poll-audit shell"><h2>投票：'+escape(case['label'])+'</h2><nav aria-label="表示を選ぶ">'+modes+'</nav><nav aria-label="投票見本を選ぶ">'+links+'</nav><p>'+escape(case['description'])+'</p><p>図版案は横組みゴシック体＋画像と同じ説明文、本文案は明朝体の縦組みです。投票はTumblr標準画面で行います。説明に当たる範囲は見本データで指定しています。</p></aside>'
            page=page.replace('<nav class="site-nav shell"',panel+'\n<nav class="site-nav shell"',1)
            page=page.replace('href="/"','href="'+BLOG+'/"').replace('action="/search"','action="'+BLOG+'/search"').replace('href="/archive"','href="'+BLOG+'/archive"')
            page=re.sub(r'href="(/day/[^\"]*)"',lambda m:'href="'+BLOG+m[1]+'"',page)
            match=next(m for m in re.finditer(r'<script\b[^>]*>.*?</script\s*>',page,re.S|re.I) if 'function prepare(container)' in m.group())
            page=page[:match.start()]+BEFORE+page[match.start():]
            page=page.replace('</body>',AFTER+'</body>')
            (dest/filename(case)).write_text(page)
    print(f'{len(cases)*2} pages: {output}')

def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root',type=Path,default=ROOT)
    parser.add_argument('--fixtures',type=Path)
    parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args()
    build(args.source_root,args.fixtures or args.source_root/'tools/fixtures/poll-layout',args.output_dir)

if __name__ == '__main__': main()

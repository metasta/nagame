#!/usr/bin/env python3
"""Compare multi-band side prose beside tall poll panels."""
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
window.pollMediaInput=[...document.querySelectorAll('.post-content img,.post-content iframe,.post-content audio,.post-content video')].map(node=>({node,attrs:['src','srcdoc','alt'].filter(name=>node.hasAttribute(name)).map(name=>[name,node.getAttribute(name)])}));
window.pollOrderInput=[...document.querySelectorAll('.post-content p,.post-content a')];
window.pollProseInput=[...document.querySelectorAll('.post-content p,.post-content a')].filter(node=>!node.closest('.poll-post,.poll-description')).map(node=>({node,text:node.textContent,href:node.getAttribute('href')}));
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
  document.body.dataset.proseRetained=String(window.pollProseInput.every(input=>input.node.isConnected&&input.node.textContent===input.text&&input.node.getAttribute('href')===input.href));
  document.body.dataset.mediaRetained=String(window.pollMediaInput.every(input=>input.node.isConnected&&input.attrs.every(([name,value])=>input.node.getAttribute(name)===value)));
  document.body.dataset.orderRetained=String(window.pollOrderInput.every((node,i)=>node.isConnected&&(i===0||!!(window.pollOrderInput[i-1].compareDocumentPosition(node)&Node.DOCUMENT_POSITION_FOLLOWING))));
  requestAnimationFrame(()=>requestAnimationFrame(()=>{
    const polls=[...document.querySelectorAll('.poll-post')];
    const labels={fits:'本文内に配置', 'too-narrow':'独立配置（残り幅が不足）', 'too-tall':'独立配置（折り返し後の高さが行長を超える）', fragmentation:'独立配置（段の中に収まらない）', 'same-row':'本文内（同じ段）', 'row-start':'本文内（段の先頭）', 'next-row':'本文内（次の段）', 'final-band':'本文内（前文の最終段）', 'no-body-neighbours':'独立表示（前後に本文なし）', 'no-previous-text':'独立配置（直前の本文なし）', 'comparison-independent':'常に独立する比較表示'};
    document.querySelector('#poll-placement-summary').textContent=polls.map((poll,i)=>(polls.length>1?(i+1)+'個目：':'')+(poll.dataset.hasCaption==='true'?'独立配置（キャプション付き）':labels[poll.dataset.reason]||'独立配置')).join(' ／ ');
    document.querySelector('#poll-placement-details').textContent=polls.map((poll,i)=>{
      const d=poll.dataset;
      return (polls.length>1?(i+1)+'個目：':'')+(d.baseWidth?'枠の基準幅'+d.baseWidth+'px、残りの利用可能幅'+d.availableWidth+'px、内容幅の減少'+d.widthReduction+'％'+(d.naturalHeight?'、折り返し後の高さ'+d.naturalHeight+'px':''):'本文の残り幅を使う対象ではありません。');
    }).join(' ／ ');
    let prefixCollisions=0;
    document.querySelectorAll('.poll-prefix-band').forEach(row=>{
      const prose=row.querySelector(':scope>.poll-prefix-flow>.typeset');
      const cells=[...row.querySelectorAll(':scope>.poll-tail-cell')].map(cell=>cell.getBoundingClientRect());
      const walker=document.createTreeWalker(prose,NodeFilter.SHOW_TEXT);
      while(walker.nextNode()){
        const node=walker.currentNode;
        if(!node.textContent.trim())continue;
        const range=document.createRange();range.selectNodeContents(node);
        [...range.getClientRects()].forEach(a=>{
          if(a.width>0&&a.height>0&&cells.some(b=>Math.min(a.right,b.right)-Math.max(a.left,b.left)>1&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>1))prefixCollisions++;
        });
      }
    });
    document.body.dataset.prefixCollisions=String(prefixCollisions);
    let sideLineOverflow=0;
    document.querySelectorAll('.poll-side-flow').forEach(flow=>{
      const text=flow.querySelector(':scope>.typeset');
      const style=getComputedStyle(text),line=parseFloat(style.columnWidth),gap=parseFloat(style.columnGap)||0;
      const top=text.getBoundingClientRect().top,used=new Set();
      const walker=document.createTreeWalker(text,NodeFilter.SHOW_TEXT);
      while(walker.nextNode()){
        if(!walker.currentNode.textContent.trim())continue;
        const range=document.createRange();range.selectNodeContents(walker.currentNode);
        [...range.getClientRects()].filter(r=>r.width>0&&r.height>0).forEach(r=>{
          used.add(Math.max(0,Math.floor((r.top-top+1)/(line+gap))));
          if(r.height>line+2)sideLineOverflow++;
        });
      }
      flow.dataset.usedBands=String(used.size);
      flow.dataset.lineLength=String(line);
    });
    document.body.dataset.sideLineOverflow=String(sideLineOverflow);
    document.body.dataset.pollReady=String(innerWidth);
  }));
}
if(document.fonts)document.fonts.ready.then(checkPollAudit);else checkPollAudit();
addEventListener('resize',checkPollAudit);
</script>'''

def design(theme: str, fixtures: Path, mode: str, root: Path | None = None) -> str:
    root = Path(root if root is not None else ROOT).resolve()
    baseline = _baseline.comparison_baseline(theme, root)
    if mode == 'side' and _baseline.POLL_MARKER in theme:
        return theme
    theme = baseline
    spec = importlib.util.spec_from_file_location('nagame_poll_side', fixtures / 'template.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.transform(theme, mode, root)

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
    return ('<section class="poll-unit">'+html+'</div><div class="poll-description">'+case['after']+'</div></section>') if case.get('after') else html+'</div>'

def build(root: Path, fixtures: Path, output: Path) -> None:
    sys.path.insert(0,str(root/'tools'))
    import preview
    from figure_flow_preview import DESCRIPTION
    cases=json.loads((fixtures/'cases.json').read_text())
    theme=(root/'nagame-theme.html').read_text()
    for mode,directory in [('side',''),('previous','previous')]:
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
            post=deepcopy(preview.fixtures()[0]);post.update({'_type':'text','PostType':'text','Title':'','Body':preview.Raw(case.get('before','')+''.join(poll_html(poll) for poll in case.get('polls',[case]))+case.get('following','')),'Caption':preview.Raw(''),'PostID':'poll-'+case['id'],'PostTitle':'投票の表示見本','PostSummary':'投票の表示見本','TagsAsClasses':'','Permalink':filename(case),'RelativePermalink':filename(case),'ReplyCount':'0','ReblogCount':'0','LikeCount':'0','NoteCount':'0','NoteCountWithLabel':'0件のリアクション','Year':'2026','MonthNumber':'12','MonthNumberWithZero':'12','DayOfMonth':'6','DayOfMonthWithZero':'06','_tags':[{'Tag':'投票','TagURL':BLOG+'/tagged/'+preview.quote('投票')}], '_blocks':{'date':True,'notreblog':True,'rebloggedfrom':False,'postnotes':False,'npf':True}})
            page=preview.render(nodes,{**context,'_posts':[post],'PostSummary':'投票の表示見本'})
            page=page.replace('<body','<body data-poll-case="'+case['id']+'" data-poll-mode="'+mode+'"',1)
            page=page.replace('</head>','<style id="tumblr-npf-defaults">'+preview.NPF_DEFAULT_CSS+'</style><style>'+PANEL_CSS+'</style></head>')
            prefix='../' if mode=='previous' else ''
            modes=''.join('<a href="'+prefix+folder+filename(case)+'"'+(' aria-current="page"' if mode==key else '')+'>'+label+'</a>' for key,folder,label in [('side','','高さに合わせる'),('previous','previous/','前の最終段方式')])
            links=''.join('<a href="'+filename(item)+'"'+(' aria-current="page"' if case['id']==item['id'] else '')+'>'+escape(item['label'])+'</a>' for item in cases if not item.get('internal'))
            panel='<aside class="poll-audit shell"><h2>高い投票と本文の段数：'+escape(case['label'])+'</h2><nav aria-label="表示を選ぶ">'+modes+'</nav><nav aria-label="投票見本を選ぶ">'+links+'</nav><p>'+escape(case['description'])+'</p><p id="poll-placement-summary" role="status" aria-live="polite">配置を計算しています。</p><details><summary>判定の内訳と出典</summary><p id="poll-placement-details"></p><p>基準の内容幅は最大500px、枠内余白24px、本文とパネルの間24px、パネル同士48px、段間40pxです。文字は縮小せず、幅を20％以上狭める必要があれば次の段へ送ります。高いパネルでは、固定の行長を保ったまま本文欄の段数を増やし、必要な横幅を実測します。前後どちらにも本文がない投票と、キャプション付き投票は独立表示のままです。</p><p>本文：<a href="https://www.aozora.gr.jp/cards/000148/files/776_14941.html">夏目漱石『草枕』第一章</a>。選択肢・長文：<a href="https://www.aozora.gr.jp/cards/000238/files/1276_31472.html">岡倉覚三著・村岡博訳『茶の本』</a>。既存の青空文庫素材を再構成した表示見本です。出典・権利の詳細はREADME.txtに記載しています。</p></details><p>高いパネルでは本文を二段・三段へ組み直して左右に添えます。各行の長さ・文字サイズは変えません。横幅が足りない場合と短いパネルは前の配置を保ちます。</p></aside>'
            if any(poll.get('after') for poll in case.get('polls', [case])):
                panel = panel.replace('</aside>', '<p>この見本では、説明文に当たる文章を指定しています。実際の投票の後ろに普通に続く文章は、本文として組みます。</p></aside>')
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
    build(args.source_root,args.fixtures or args.source_root/'tools/fixtures/poll-side',args.output_dir)

if __name__ == '__main__': main()

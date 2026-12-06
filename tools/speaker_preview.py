#!/usr/bin/env python3
import argparse
from copy import deepcopy
from html import escape
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys

ROOT=Path(__file__).resolve().parent.parent
HERE=ROOT/'tools/fixtures/speakers-ui'
OUT=ROOT/'preview/speakers'
sys.path.insert(0,str(ROOT/'tools'))
import preview
import reblog_preview as rb
from figure_flow_preview import DESCRIPTION

ASSETS=ROOT/'tools/fixtures/figure-flow/assets'
METASTA='https://64.media.tumblr.com/avatar_d872bc8d3ba5_64.pnj'
BLOG='https://nagame-theme.tumblr.com'
CASES=[]

PANEL_CSS='''
.speaker-review { margin:0 auto 1rem; padding:1rem 0; border-bottom:1px solid var(--rule); font:13px/1.7 var(--font-ui); color:var(--muted); writing-mode:horizontal-tb; }
.speaker-review h2 { margin:0 0 .5rem; font:600 15px/1.6 var(--font-ui); color:var(--ink); }
.speaker-review nav { display:flex; flex-wrap:wrap; gap:.4rem; margin:.6rem 0; }
.speaker-review nav a { display:block; padding:.25rem .6rem; border:1px solid var(--rule); border-radius:3px; color:inherit; text-decoration:none; }
.speaker-review nav a[aria-current] { border-color:#79776e; color:var(--ink); background:color-mix(in srgb,var(--ink) 5%,var(--paper)); }
.speaker-review p { margin:.5rem 0; }
@media print { .speaker-review { display:none; } }
'''
BEFORE=r'''<script>
(() => {
const root=document.querySelector('.post-reading');
const exclude='.answer-person,.reblog-author,.post-title,.post-colophon,script,style,template';
const nodes=[...root.querySelectorAll('p,blockquote,figure,figcaption,img,a[href],h1,h2,h3,ul,ol,li,br')].filter(e=>!e.closest(exclude));
window.speakerAudit={root,nodes,links:nodes.filter(e=>e.matches('a[href]')).map(e=>[e,e.getAttribute('href')]),images:nodes.filter(e=>e.matches('img')).map(e=>[e,e.getAttribute('src'),e.getAttribute('alt')])};
})();
</script>'''
AFTER=r'''<script>
function checkSpeakerAudit(){
const a=window.speakerAudit;
const result={nodesRetained:a.nodes.every(n=>n.isConnected&&a.root.contains(n)),linksRetained:a.links.every(([n,h])=>n.getAttribute('href')===h),imagesRetained:a.images.every(([n,s,t])=>n.getAttribute('src')===s&&n.getAttribute('alt')===t)};
Object.assign(document.body.dataset,Object.fromEntries(Object.entries(result).map(([k,v])=>[k,String(v)])));
document.body.dataset.readyWidth=String(innerWidth);
}
function speakerReady(){requestAnimationFrame(()=>requestAnimationFrame(checkSpeakerAudit));}
if(document.fonts)document.fonts.ready.then(speakerReady);else speakerReady();
addEventListener('resize',speakerReady);
</script>'''

def filename(c):return 'index.html' if c['id']=='index' else c['id']+'.html'

def build(source_root=ROOT, output_dir=None):
    global ROOT, HERE, OUT, ASSETS, CASES
    ROOT=Path(source_root).resolve()
    HERE=ROOT/'tools/fixtures/speakers-ui'
    OUT=Path(output_dir).resolve() if output_dir is not None else ROOT/'preview/speakers'
    ASSETS=ROOT/'tools/fixtures/figure-flow/assets'
    CASES=json.loads((HERE/'cases.json').read_text())
    spec=importlib.util.spec_from_file_location('speaker_prototype',HERE/'template.py'); proto=importlib.util.module_from_spec(spec); spec.loader.exec_module(proto)
    media_spec=importlib.util.spec_from_file_location('speaker_media',HERE/'media.py'); media=importlib.util.module_from_spec(media_spec); media_spec.loader.exec_module(media)
    theme=(ROOT/'nagame-theme.html').read_text()
    for mode,folder in [('proposed',''),('current','current')]:
        dest=OUT/folder; (dest/'assets').mkdir(parents=True,exist_ok=True)
        for asset in ASSETS.iterdir():
            if asset.is_file():shutil.copy2(asset,dest/'assets'/asset.name)
        for asset in (HERE/'assets').iterdir():shutil.copy2(asset,dest/'assets'/asset.name)
        shutil.copy2(ROOT/'LICENSE.txt',dest/'LICENSE.txt')
        t=media.transform(proto.transform(theme)) if mode=='proposed' else (ROOT/'tools/fixtures/speakers-baseline.html').read_text()
        t=t.replace(rb.FONT_URL,'assets/AsebiMincho2-Light.woff2')
        settings=preview.MetaSettings();settings.feed(t)
        ctx={**settings.defaults,'select:Font':preview.Raw(next(v for title,v in settings.fonts if title=='Asebi2')),'select:LineLength':'26rem','if:InkBleed':'0','if:Ink bleed':'0','Title':'長雨','Name':'nagame-theme','Description':DESCRIPTION,'MetaDescription':'長雨：話者と発言の表示見本。','Favicon':'assets/avatar.svg','PortraitURL-64':'assets/avatar.svg','PortraitURL-96':'assets/avatar.svg','AvatarShape':'circle','RSS':BLOG+'/rss','BlogURL':'./index.html','BlogLanguage':'ja','CopyrightYears':'2014–2026','CustomCSS':preview.Raw(''),'SearchQuery':'','_pages':[],'PreviousPost':'','NextPost':'','PostSummary':'話者と発言の表示見本','_blocks':{'showtitle':True,'showdescription':True,'description':True,'showavatar':True,'indexpage':False,'permalinkpage':True,'postsummary':True,'permalinkpagination':False,'pagination':False,'daypagination':False}}
        parsed=preview.parse(t)
        for c in CASES:
            post=rb.fixture_post(c,preview)
            post['DayOfMonth']='6'; post['DayOfMonthWithZero']='06'
            post['_tags']=[{'Tag':tag,'TagURL':'#'} for tag in ['回答' if c['post_type']=='answer' else 'リブログ','表示確認']]
            page=preview.render(parsed,{**ctx,'_posts':[post]})
            page=page.replace('<body','<body data-speaker-case="'+c['id']+'" data-speaker-mode="'+mode+'"',1)
            page=page.replace('</head>','<style>'+preview.NPF_DEFAULT_CSS+'</style><style>'+PANEL_CSS+'</style></head>')
            pre='../' if mode=='current' else ''
            modes=''.join('<a href="'+pre+sub+filename(c)+'"'+(' aria-current="page"' if mode==key else '')+'>'+label+'</a>' for key,sub,label in [('proposed','','ラベルと画像の組み方を整理'),('current','current/','採用前の表示')])
            choices=''.join('<a href="'+filename(item)+'"'+(' aria-current="page"' if c['id']==item['id'] else '')+'>'+escape(item['label'])+'</a>' for item in CASES if not item.get('internal'))
            panel='<aside class="speaker-review shell"><h2>話者と発言の表示：'+escape(c['label'])+'</h2><nav aria-label="表示案">'+modes+'</nav><nav aria-label="投稿の見本">'+choices+'</nav><p>'+escape(c['description'])+'</p><p>質問と回答は名前に説明を添え、リブログの追記は記号とIDで示します。元画像は話者表示を本文側に置き、同じ段に組みます。</p></aside>'
            page=page.replace('<nav class="site-nav shell"',panel+'<nav class="site-nav shell"',1)
            page=page.replace('href="/"','href="'+BLOG+'/"').replace('action="/search"','action="'+BLOG+'/search"').replace('href="/archive"','href="'+BLOG+'/archive"')
            page=re.sub(r'href="(/day/[^\"]*)"',lambda m:'href="'+BLOG+m[1]+'"',page)
            matches=[m for m in re.finditer(r'<script\b[^>]*>.*?</script\s*>',page,re.I|re.S) if 'function prepare(container)' in m.group()]
            assert len(matches)==1
            p=matches[0].start();page=page[:p]+BEFORE+page[p:]
            page=page.replace('</body>',AFTER+'</body>')
            (dest/filename(c)).write_text(page)
    (OUT/'cases.json').write_text(json.dumps([{'id':c['id'],'label':c['label'],'description':c['description']} for c in CASES],ensure_ascii=False,indent=2)+'\n')
    print(f'{len(CASES)*2} comparison pages: {OUT}')

def main():
    parser=argparse.ArgumentParser(description='Render accepted speaker layouts and the frozen pre-adoption theme.')
    parser.add_argument('--source-root',type=Path,default=ROOT)
    parser.add_argument('--output-dir',type=Path)
    args=parser.parse_args()
    build(args.source_root,args.output_dir)

if __name__=='__main__':main()

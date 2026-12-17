#!/usr/bin/env python3
"""Compare adopted contextual numeral orientation through the actual theme."""
from __future__ import annotations
import argparse
from copy import deepcopy
from html import escape
import importlib.util
import json
from pathlib import Path
import re
import sys
ROOT=Path(__file__).resolve().parent.parent
PAGES={'System':'system.html','Seiji':'seiji.html','SystemGothic':'system-gothic.html','SeijiGothic':'seiji-gothic.html'}
CSS='''
.number-audit { margin:1rem auto; padding:.75rem 0; border-bottom:1px solid var(--rule); color:var(--muted); font:13px/1.7 var(--font-ui); writing-mode:horizontal-tb; }
.number-audit h1 { margin:0 0 .4rem; color:var(--ink); font:600 16px/1.6 var(--font-ui); }
.number-audit p { margin:.35rem 0; }
.number-audit label { display:block; margin:.5rem 0; }
.number-audit select { margin-inline-start:.5rem; max-width:100%; padding:.2rem; font:inherit; color:var(--ink); background:var(--paper); }
.number-audit nav { display:flex; flex-wrap:wrap; gap:.35rem; margin:.5rem 0; }
.number-audit nav a,.number-audit nav span { padding:.15rem .5rem; border:1px solid var(--rule); border-radius:3px; color:inherit; text-decoration:none; }
.number-audit nav [aria-current] { border-color:var(--ink); color:var(--ink); }
@media print { .number-audit { display:none; } }
'''
HEAD='''<script>(()=>{document.documentElement.dataset.numberMode=new URLSearchParams(location.search).get('numbers')==='current'?'current':'context';})();</script>'''
SCRIPT='''<script>(()=>{
 const select=document.getElementById('number-select');const mode=document.documentElement.dataset.numberMode;select.value=mode;
 const supported=typeof Intl.Segmenter==='function'&&CSS.supports('text-combine-upright','all');
 document.getElementById('number-status').textContent=mode==='context'&&!supported?'このブラウザは必要な機能に未対応のため、現行表示を保っています。':'追加の処理で向きを変えた数字：'+document.querySelectorAll('.nagame-vertical-number').length+'箇所。';
 document.querySelectorAll('.number-audit nav a').forEach(a=>{const u=new URL(a.getAttribute('href'),location.href);u.searchParams.set('numbers',mode);a.href=u.href;});
 select.addEventListener('change',()=>{const u=new URL(location.href);u.searchParams.set('numbers',select.value);location.assign(u.href);});
})();</script>'''.encode('ascii','backslashreplace').decode('ascii')

def load_runtime(root):
 spec=importlib.util.spec_from_file_location('nagame_numbers_runtime',root/'tools/preview.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);return m

def samples(m):
 cases=[]
 def case(name,label,html,expected,tag='p'):
  cases.append({'id':name,'label':label,'html':html,'text':m.plain(html),'expected_auto':expected})
  content='<'+tag+' id="probe-'+name+'">'+html+'</'+tag+'>'
  if tag=='li':content='<ul>'+content+'</ul>'
  if tag=='footer':content=content.replace('<footer ','<footer class="source" ',1)
  return '<section id="case-'+name+'" data-number-case="'+name+'" data-expected-auto="'+escape(json.dumps(expected),quote=True)+'"><h3>'+escape(label)+'</h3>'+content+'</section>'
 rows=[
 ('volumes','巻数・人数','第3巻、第12巻。3人と16人で読む。',['3','12','3','16']),
 ('dates','年月日','2026年12月8日、昭和19年3月。',['12','8','19','3']),
 ('lengths','一桁から四桁','第1巻、第16巻、第341巻、第2026巻。',['1','16']),
 ('boundaries','段落の先頭と末尾','12月に読み、残りは3。',['12','3']),
 ('japanese-brackets','和文の括弧・句読点','作品「12」と図（3）。12、16。',['12','3','12','16']),
 ('ascii-brackets','半角の括弧・記号付き','作品(12)と式+3、-3、3.14、1/2、12:30、10%。',[]),
 ('quantities','数量と単位','重さ10kgと10 kg、長さ3cm、10％、10万部、3冊、12円。',['10','3','12']),
 ('latin','型番と欧文の一部','型番A12、CSS3、ISO 8601、Windows 11、Chapter 12、12 options。',[]),
 ('grouping','桁区切り・範囲・日付','価格10,000円、12,34、3-12、3〜12、12/31、2026-12-08。',['3','12']),
 ('japanese-space','入力済みの空白','第 12 巻、第　3　巻。',['12','3']),
 ('english-only','欧文だけの段落','In Chapter 12, the 3 readers discuss The Book of Tea.',[]),
 ('numeric-only','数字だけの段落','12',[]),
 ('fullwidth','全角数字・漢数字','第１２巻、２０２６年、第三巻。',[]),
 ('english-lang','欧文指定の範囲','作品<span lang="en">12</span>と第12巻。',['12']),
 ('links','数字全体を含むリンク','第<a id="number-link" href="https://www.aozora.gr.jp/cards/000148/card776.html">12</a>巻を読む。',['12']),
 ('latin-link','リンクの境界越しにも欧文を保護','Windows <a href="https://example.com/11">11</a>と型番A<a href="https://example.com/12">12</a>。',[]),
 ('url','URLとメールアドレス','資料https://example.com/12と連絡先reader12@example.com。',[]),
 ('url-japanese','日本語を含むURL','資料<a href="https://example.com/資料/第12巻">https://example.com/資料/第12巻</a>。第3章。',['3']),
 ('split','数字の途中にリンク・装飾','第1<a href="https://example.com/2">2</a>巻、第1<b>6</b>巻、第12<a href="https://example.com/34">34</a>巻。',[]),
 ('after-split','装飾をまたぐ数字に続く巻数','第1<b>2</b>巻、第3巻、<i>第4巻</i>、第<a href="#post-numbers-main">56</a>巻。',['3','56']),
 ('bold','数字全体が太字','第<strong>12</strong>巻を<b>3</b>冊読む。',['12','3']),
 ('italic','採用済みの斜体・傍点処理を保つ','<i>第12巻と3冊</i>、第<i>12</i>巻、<i>Chapter 12</i>。',[]),
 ('emphasis-brackets','強調内でも全角括弧を統一','<i>作品（3）と第12巻</i>',[]),
 ('emphasis-url','強調内でもURL全体を保護','<i>和文https://example.com/資料/第12巻</i>',[]),
 ('horizontal-span','縦組み中の横組み指定','第<span style="writing-mode:horizontal-tb">12</span>巻と第3巻。',['3']),
 ('nested-blocks','別ブロックの数字はつなげない','<div>第1</div><div>2巻</div>',['1','2'], 'div'),
 ('source-footer','出典の裸テキスト','第12巻の3冊。',['12','3'],'footer'),
 ('ruby','ルビの親文字と読み','第<ruby>12<rt id="reading-number">12</rt></ruby>巻と<ruby>3<rt>さん</rt></ruby>冊。',['12','3']),
 ('manual','明示した正立・縦中横','第<span id="manual-tcy" class="tcy">12</span>巻と<span id="manual-upright" class="upright">3</span>冊。',[]),
 ('long-upright','長い正立範囲は行を分けられるまま','<span class="upright">ABCDEFGHIJKLMNOPQRSTUVWXYZABCDEFGHIJKLMNOPQRSTUVWXYZ</span>。',[]),
 ('nested-link','リンク内の入れ子と数字','<a href="https://example.com/nested">第<strong><span>12</span></strong>巻</a>。<a href="https://example.com/em"><i>作品（3）と第12巻</i></a>。',['12']),
 ('orientation','原稿で指定した文字の向き','第<span style="text-orientation:sideways">12</span>巻と<span style="text-orientation:upright">16</span>冊。',[]),
 ('code','コードとの境界','第12<code>abc</code>巻。<code id="number-code">12月3日</code>と<kbd>12</kbd>。',[]),
 ('br','改行を越えて結合しない','第1<br>2巻と、1<br>6冊。',[]),
 ('grapheme','キーキャップと異体字','第1️⃣巻と𠮷野の第12巻、葛󠄀の第3巻。',['12','3']),
 ]
 body=''.join(case(*row) for row in rows)
 body+=case('heading','本文の見出し','第12章の3つの茶室',['12','3'],'h4')
 body+=case('list','リスト内の本文','第12章を3回読む。',['12','3'],'li')
 body+=case('quote','引用形式の本文','第12巻から3冊を読む。',['12','3'],'blockquote')
 body+=case('chat','会話の本文','<span class="npf_chat">第12巻を3冊。</span>',['12','3'])
 tea='茶室（数寄屋）は単なる小家で、それ以外のものをてらうものではない、いわゆる茅屋に過ぎない。数寄屋の原義は「好き家」である。'
 long=('第12章の3冊について読む。'+tea)*12
 body+=case('long','長文の改段',long,['12','3']*12)
 body+='<p class="source">数字・日付・数量・欧文は組版確認用の作例です。長文の和文は岡倉覚三著・村岡博訳『茶の本』第四章（ルビ省略）。<a href="https://www.aozora.gr.jp/cards/000238/card1276.html">青空文庫・作品カード</a>。原文へ巻数等を追加した資料ではなく、作例と抜粋を交互に並べています。</p>'
 main=deepcopy(m.fixtures()[0]);main.update({'Title':'本文の数字と縦中横','PostTitle':'本文の数字と縦中横','PostID':'numbers-main','Permalink':'#post-numbers-main','Body':m.Raw(body),'TagsAsClasses':'','_tags':[]});posts=[main]
 for kind in ['short','long']:
  post=deepcopy(next(f for f in m.fixtures() if f.get('_fixture_case')=='photo-caption-'+kind))
  content='第12巻から3冊を読む。'+(tea*3 if kind=='long' else '')
  caption='<p id="probe-caption-'+kind+'" data-number-case="caption-'+kind+'" data-expected-auto="'+escape(json.dumps(['12','3'] if kind=='long' else []),quote=True)+'">'+content+'</p>'
  cases.append({'id':'caption-'+kind,'label':('長い縦組み' if kind=='long' else '短い横組み')+'図注','html':content,'text':m.plain(content),'expected_auto':['12','3'] if kind=='long' else []})
  post.update({'PostID':'numbers-caption-'+kind,'Permalink':'#post-numbers-caption-'+kind,'Caption':m.Raw(caption),'Title':'','PostTitle':'','TagsAsClasses':'','_tags':[],'SourceURL':'','SourceTitle':''});posts.append(post)
 post=deepcopy(next(f for f in m.fixtures() if f.get('_type')=='answer'))
 question='12月に第3巻を読めますか。'
 post.update({'PostID':'numbers-question','Permalink':'#post-numbers-question','Question':m.Raw('<span id="probe-question" data-number-case="question" data-expected-auto="[&quot;12&quot;,&quot;3&quot;]">'+question+'</span>'),'Replies':m.Raw('<p>第12巻から3冊を読みます。</p>'),'TagsAsClasses':'','_tags':[]})
 cases.append({'id':'question','label':'質問の裸テキスト','html':question,'text':question,'expected_auto':['12','3']});posts.append(post)
 post=deepcopy(next(f for f in m.fixtures() if f.get('_type')=='chat'))
 line='<span id="probe-chat-line" data-number-case="chat-line" data-expected-auto="[&quot;12&quot;,&quot;3&quot;]">12月に第3巻を読む。</span>'
 post.update({'PostID':'numbers-chat','Permalink':'#post-numbers-chat','Title':'台詞と話者名','PostTitle':'台詞と話者名','_lines':[{'Label':'reader12:','Line':m.Raw(line),'_blocks':{'label':True}}],'TagsAsClasses':'','_tags':[]})
 cases.append({'id':'chat-line','label':'台詞先頭と話者ID','html':'12月に第3巻を読む。','text':'12月に第3巻を読む。','expected_auto':['12','3']});posts.append(post)
 for id,label,html,expected in [('site-title','題名','第12巻の茶室',['12']),('description-bare','説明文の裸テキスト','第12巻の3冊を読む。',['12','3']),('description-paragraph','説明文の段落とリンク','作品（3）と<a href="https://example.com/12">第12巻</a>。',['3','12'])]:
  cases.append({'id':id,'label':label,'html':html,'text':m.plain(html),'expected_auto':expected})
 return cases,posts

def controls(m,font):
 nav=''.join('<span aria-current="page">'+escape(m.FONT_LABELS[f])+'</span>' if f==font else '<a href="'+file+'">'+escape(m.FONT_LABELS[f])+'</a>' for f,file in PAGES.items())
 return ('<aside class="number-audit shell"><h1>長雨：縦組み全体の数字の向き</h1><label for="number-select">数字の組み方<select id="number-select"><option value="current">追加処理なし（比較用）</option><option value="context" selected>縦組み全体へ適用（採用済み）</option></select></label><nav aria-label="書体の比較">'+nav+'</nav><p id="number-status" role="status"></p>'
 '<p>和文の中で独立した半角数字を、1桁は正立・2桁は縦中横にします。3桁以上、欧文・型番・単位・小数などのまとまりは横倒しのままです。入力した文字と空白は変えません。</p>'
 '<p>リンクやルビの親文字も文脈を見ます。数字がリンクや装飾をまたぐ場合は一つに組み直しません。強調内は再処理せず、全角括弧とURLも共通の判定を使います。明示した正立・縦中横、読み・コード・話者・短い横組み図注は保ちます。説明文・題名・質問・出典・台詞も対象です。</p>'
 '<p>数字だけの段落や半角記号付きの数式・範囲は自動処理を控えます。採用済みの処理を使う統合見本です。追加の数字処理だけを比較用に切り替えます。切替時は初回から組み直します。<a href="cases.json">比較条件</a>／<a href="https://www.w3.org/TR/jlreq/">JLREQ</a>／<a href="https://www.w3.org/TR/css-writing-modes-4/#text-combine-upright">CSS仕様</a></p></aside>')

def build(root,out,font='Seiji'):
 m=load_runtime(root);template=(root/'nagame-theme.html').read_text();settings=m.MetaSettings();settings.feed(template);stacks=m.font_stacks(settings);cases,posts=samples(m)
 marker='  prepareVerticalNumbers(document);';assert template.count(marker)==1;template=template.replace(marker,"  if (document.documentElement.dataset.numberMode === 'context') prepareVerticalNumbers(document);")
 out.mkdir(parents=True,exist_ok=True);nodes=m.parse(template)
 probe_ids=['probe-'+case['id'] for case in cases];assert len(probe_ids)==len(set(probe_ids))
 for f,file in PAGES.items():
  c=dict(settings.defaults);c.update({'select:Font':m.Raw(stacks[f]),'select:LineLength':'26rem','select:Color mode':'light','if:InkBleed':'0','if:Ink bleed':'0','Title':'第12巻の茶室','Name':m.BLOG_NAME,'Description':m.Raw('<span id="probe-description-bare" data-number-case="description-bare" data-expected-auto="[&quot;12&quot;,&quot;3&quot;]">第12巻の3冊を読む。</span><p id="probe-description-paragraph" data-number-case="description-paragraph" data-expected-auto="[&quot;3&quot;,&quot;12&quot;]">作品（3）と<a href="https://example.com/12">第12巻</a>。</p>'),'MetaDescription':'長雨の縦組み全体の数字を比べる統合見本。','Favicon':m.graphic(),'PortraitURL-64':m.graphic(width=64,height=64),'PortraitURL-96':m.graphic(width=96,height=96),'AvatarShape':'circle','RSS':'#rss','BlogURL':'index.html','BlogLanguage':'ja','CopyrightYears':'2014–2026','CustomCSS':m.Raw(''),'SearchQuery':'','_posts':posts,'_pages':[],'_blocks':{'showtitle':True,'showdescription':True,'showavatar':True,'indexpage':True,'permalinkpage':False,'pagination':False,'permalinkpagination':False,'daypagination':False,'daypage':False,'postsummary':False,'searchpage':False,'nosearchresults':False,'tagpage':False,'haspages':False,'askenabled':False,'submissionsenabled':False}})
  page=m.render(nodes,c);assert not m.BLOCK.search(page) and not m.VARIABLE.search(page)
  page=page.replace('<h1 class="site-title">','<h1 class="site-title" id="probe-site-title" data-number-case="site-title" data-expected-auto="[&quot;12&quot;]">',1)
  for case in cases:assert page.count('data-number-case="'+case['id']+'"')==1,case['id']
  for id in probe_ids:assert page.count('id="'+id+'"')==1,id
  storage='nagame-number-preview-'+f;page=page.replace('nagame-color-mode',storage)
  reset='<script>try{localStorage.removeItem('+json.dumps(storage)+')}catch(_){}</script>'
  page=page.replace('<head>','<head>'+HEAD,1).replace('<script>',reset+'<script>',1).replace('</head>','<style>'+m.NPF_DEFAULT_CSS+'</style><style>'+CSS+'</style></head>',1)
  page=page.replace('<nav class="site-nav shell"',controls(m,f)+'<nav class="site-nav shell"',1).replace('</body>',SCRIPT+'</body>')
  (out/file).write_text(page)
  if f==font:(out/'index.html').write_text(page)
 manifest={'production':re.search(r'\bnagame v([^\s]+)',template).group(1),'modes':['current','context'],'default':'context','pages':PAGES,'cases':cases,'probe_ids':probe_ids,'prototype_only':False,'source_characters_unchanged':True,'mode_switch':'query reload before initial layout','scope':'vertical reading text and site title; existing i/em policy preserved','limitations':['ASCII punctuation clusters, numeric-only blocks left unchanged','numbers spanning text nodes are not reconstructed','real smartphone testing remains separate from desktop Safari automation']}
 (out/'cases.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n');print('PASS:',len(cases),'cases;',len(probe_ids),'probes; four fonts + index');print(out/'index.html')

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-root',type=Path,default=Path(__file__).resolve().parent.parent);p.add_argument('--output-dir',type=Path,default=ROOT/'preview/numbers');p.add_argument('--font',choices=tuple(PAGES),default='Seiji');a=p.parse_args();build(a.source_root.resolve(),a.output_dir.resolve(),a.font)
if __name__=='__main__':main()

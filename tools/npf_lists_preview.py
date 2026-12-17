#!/usr/bin/env python3
"""Generate self-checking DOM fixtures for conservative native NPF list repair."""
from pathlib import Path
from html import escape
from urllib.parse import quote
import argparse
import json
import shutil

ROOT = Path(__file__).resolve().parent.parent
BEFORE = r'''<script>
window.npfListInputs=[...document.querySelectorAll('.fixture')].map(section=>{
  const info=JSON.parse(decodeURIComponent(section.dataset.case));
  const content=section.querySelector('.post-content');
  const items=[...content.querySelectorAll('li')];
  return {section,info,content,html:content.innerHTML,items,
    children:items.map(item=>({item,children:[...item.childNodes].map(node=>({node,text:node.textContent}))})),
    links:[...content.querySelectorAll('a')].map(node=>({node,href:node.getAttribute('href'),text:node.textContent}))};
});
</script>'''
AFTER = r'''<script>
(() => {
  const ownText=item=>{
    const copy=item.cloneNode(true);
    copy.querySelectorAll('ul,ol').forEach(node=>node.remove());
    copy.querySelectorAll('br').forEach(node=>node.replaceWith(document.createTextNode(String.fromCharCode(10))));
    return copy.textContent;
  };
  const signature=content=>[...content.querySelectorAll('li')].map(item=>{
    let count=0;
    for(let parent=item.parentElement;parent&&parent!==content;parent=parent.parentElement)
      if(parent.matches('ul,ol'))count++;
    return {tag:item.parentElement.tagName.toLowerCase(),level:count-1,text:ownText(item)};
  });
  const results=window.npfListInputs.map(input=>{
    const checks={
      itemsRetained:input.items.every(node=>node.isConnected&&input.content.contains(node)),
      inlineRetained:input.children.every(record=>record.children.every(child=>child.node.parentNode===record.item&&child.node.textContent===child.text)),
      linksRetained:input.links.every(link=>link.node.isConnected&&link.node.getAttribute('href')===link.href&&link.node.textContent===link.text),
      orderRetained:input.items.every((item,i)=>i===0||!!(input.items[i-1].compareDocumentPosition(item)&Node.DOCUMENT_POSITION_FOLLOWING)),
      expectedChange:input.info.changed?input.content.innerHTML!==input.html:input.content.innerHTML===input.html
    };
    if(input.info.expected_items)checks.hierarchy=JSON.stringify(signature(input.content))===JSON.stringify(input.info.expected_items);
    if(input.info.expected_list_count!==undefined)checks.listCount=input.content.querySelectorAll('ul,ol').length===input.info.expected_list_count;
    if(input.info.changed)checks.orderedStarts=[...input.content.querySelectorAll('ol')].every(list=>list.start===1&&!list.hasAttribute('start'));
    const stable=input.content.innerHTML;
    restoreNpfListSources();
    checks.idempotent=input.content.innerHTML===stable;
    const passed=Object.values(checks).every(Boolean);
    input.section.dataset.passed=String(passed);
    input.section.dataset.result=JSON.stringify(checks);
    input.section.querySelector('.result').textContent=(passed?'PASS':'FAIL')+' '+JSON.stringify(checks);
    return {id:input.info.id,passed:passed,checks:checks};
  });
  document.body.dataset.npfListResults=JSON.stringify(results);
  document.body.dataset.npfListFailures=JSON.stringify(results.filter(result=>!result.passed));
  document.body.dataset.npfListPassed=String(results.filter(result=>result.passed).length);
  document.body.dataset.npfListReady='true';
  document.querySelector('#summary').textContent=results.filter(result=>result.passed).length+'/'+results.length+' passed';
})();
</script>'''


def build(fixtures: Path, output: Path) -> None:
    cases=json.loads((fixtures/'cases.json').read_text())
    sections=[]
    for case in cases:
        encoded=case.get('encoded_override',quote(json.dumps(case['raw'],ensure_ascii=False,separators=(',',':')),safe=''))
        # URI-encode the JSON directly; the generic preview plain() conversion
        # must not strip literal angle-bracket strings from native NPF text.
        info={key:value for key,value in case.items() if key not in {'raw','html','encoded_override'}}
        source='<template class="npf-list-source" data-npf="'+escape(encoded,quote=True)+'"></template>'
        sections.append('<section class="fixture" data-case="'+quote(json.dumps(info,ensure_ascii=False),safe='')+'"><h2>'+escape(case['label'])+'</h2><p class="result">Waiting</p><article class="post">'+source+'<div class="post-layout"><div class="post-reading"><div class="post-content">'+case['html']+'</div></div></div></article></section>')
    css='body{max-width:1000px;margin:2rem auto;padding:0 1rem;font:15px/1.7 system-ui,sans-serif;background:#fafaf7;color:#292925}.fixture{padding:1rem;margin:1.5rem 0;border:1px solid #bbb}.fixture[data-passed="false"]{border:3px solid #a22}.result{font:12px/1.7 ui-monospace,monospace;overflow-wrap:anywhere}h2{font-size:18px}ul,ol{padding-left:2em}li{margin:.2em 0}a{color:#28646a}'
    html='<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Native NPF list regression</title><style>'+css+'</style><body><h1>Native NPF list regression</h1><p id="summary">Waiting</p><p>Structural tests only. Original LI, inline nodes and links are retained; negative cases remain unchanged.</p>'+''.join(sections)+BEFORE+'<script>'+(fixtures/'restore.js').read_text()+'</script>'+AFTER+'</body></html>'
    output.mkdir(parents=True,exist_ok=True)
    (output/'index.html').write_text(html)
    shutil.copy2(fixtures/'README.txt',output/'README.txt')
    print(str(len(cases))+' self-checking fixtures: '+str(output/'index.html'))


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root',type=Path,default=ROOT)
    parser.add_argument('--fixtures',type=Path)
    parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args()
    build(args.fixtures or args.source_root/'tools/fixtures/npf-lists',args.output_dir)


if __name__=='__main__':main()

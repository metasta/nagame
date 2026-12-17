"""Local-only reblog typography transformation; preserve the production source."""
from pathlib import Path
import re
FIXTURES=Path(__file__).resolve().parent
ADOPTION_MARKER = 'Adopted reblog typography.'
TRAIL='''<div class="reblog-trail">
{block:Reblogs}<section class="reblog-entry{block:isOriginalEntry} is-original{/block:isOriginalEntry}">
<p class="reblog-author"><span class="reblog-role">投稿</span><span class="reblog-name">{Username}</span>{block:IsActive}{block:HasPermalink}<a class="reblog-author-link" href="{Permalink}" aria-label="{Username}の投稿"></a>{/block:HasPermalink}{/block:IsActive}{block:IsDeactivated}<span class="reblog-state">退会済み</span>{/block:IsDeactivated}</p>
<div class="reblog-body">{Body}</div>
</section>{/block:Reblogs}
</div>'''

def transform(theme:str)->str:
    if ADOPTION_MARKER in theme:
        return theme
    pattern=r'\{block:RebloggedFrom\}<div class="reblog-trail">.*?</div>\{/block:RebloggedFrom\}'
    theme,n=re.subn(pattern,lambda _: '{block:RebloggedFrom}'+TRAIL+'{/block:RebloggedFrom}',theme,count=1,flags=re.S)
    if n!=1:raise ValueError('Text trail boundary changed')
    for kind,field in [('Photo','Caption'),('Panorama','Caption'),('Photoset','Caption'),('Audio','Caption'),('Video','Caption'),('Link','Description')]:
        original='{block:'+kind+'}{block:'+field+'}<div class="post-caption">{'+field+'}</div>{/block:'+field+'}{/block:'+kind+'}'
        replacement='{block:'+kind+'}{block:NotReblog}{block:'+field+'}<div class="post-caption">{'+field+'}</div>{/block:'+field+'}{/block:NotReblog}{block:RebloggedFrom}<div class="post-caption reblog-caption">'+TRAIL+'<template class="reblog-fallback-source">{'+field+'}</template></div>{/block:RebloggedFrom}{/block:'+kind+'}'
        if theme.count(original)!=1:raise ValueError(kind+' caption boundary changed')
        theme=theme.replace(original,replacement,1)
    early='  // Reuse the existing gallery frame and measured placement for single images.'
    if theme.count(early)!=1:raise ValueError('Early media boundary changed')
    theme=theme.replace(early,(FIXTURES/'fallback.js').read_text()+early,1)
    theme=theme.replace("const answerImageScope = '.answer-original, .answer-replies';", "const answerImageScope = '.answer-original, .answer-replies, .reblog-body, .reblog-fallback';", 1)
    theme=theme.replace('</style>','/* '+ADOPTION_MARKER+' */\n'+(FIXTURES/'prototype.css').read_text()+'\n</style>',1)
    anchor='  function prepare(container) {'
    if theme.count(anchor)!=1:raise ValueError('prepare boundary changed')
    theme=theme.replace(anchor,'  const preparedReblogContainers = new WeakSet();\n'+anchor+'\n    if (preparedReblogContainers.has(container)) return;\n    preparedReblogContainers.add(container);',1)
    # Skip bodies beneath an intermediate native trail; each recursive trail owns its bodies.
    old="          node.querySelectorAll('.reblog-body').forEach(prepare);"
    new="          node.querySelectorAll('.reblog-body').forEach(body => {\n            if (body.closest('.reblog-trail') === node && !body.closest('.reblog-entry[hidden]')) prepare(body);\n          });"
    if theme.count(old)!=1:raise ValueError('trail preparation boundary changed')
    theme=theme.replace(old,new,1)
    anchor='  const shortCaptions = [];'
    theme=theme.replace(anchor,(FIXTURES/'prototype.js').read_text()+anchor,1)
    old="  document.querySelectorAll('.post-caption').forEach(caption => {\n    if (captionInfo(caption)) caption.classList.add('is-body');\n    else shortCaptions.push(caption);\n  });"
    new="""  document.querySelectorAll('.post-caption').forEach(caption => {
    if (caption.matches('.reblog-caption')) {
      const entries = [...caption.querySelectorAll(':scope > .reblog-trail > .reblog-entry')].filter(entry => !entry.hidden);
      const fallback = caption.querySelector(':scope > .reblog-fallback');
      if (entries.length) {
        if (fallback) fallback.hidden = true;
        entries.forEach(entry => {
          const body = entry.querySelector(':scope > .reblog-body');
          if (captionInfo(body)) { entry.classList.add('reblog-long'); prepare(body); }
          else { entry.classList.add('reblog-short'); shortCaptions.push(body); }
        });
      } else if (fallback) {
        if (captionInfo(fallback)) { caption.classList.add('reblog-legacy-body'); prepare(fallback); }
        else shortCaptions.push(fallback);
      }
    } else if (captionInfo(caption)) caption.classList.add('is-body');
    else shortCaptions.push(caption);
  });"""
    if theme.count(old)!=1:raise ValueError('caption classification boundary changed')
    theme=theme.replace(old,new,1)
    flow_anchor='  let figureRevision = 0;'
    if theme.count(flow_anchor)!=1:raise ValueError('Caption flow boundary changed')
    theme=theme.replace(flow_anchor,(FIXTURES/'caption-flows.js').read_text()+flow_anchor,1)
    # A short plain-text commentary can use its natural vertical length.
    anchor='  let pending = false;'
    new="""  const compactReblogFlows = flows.filter(({ flow, nodes }) => {
    const body = flow.parentElement;
    return body.matches('.reblog-body') && !body.closest('.reblog-caption') &&
      [...body.children].filter(child => !child.hidden).length === 1 &&
      Array.from(body.textContent.trim()).length <= 120 &&
      !body.querySelector('h1,h2,h3,h4,h5,h6,blockquote,ul,ol,pre,table,figure,picture,img,video,audio,iframe,.reblog-trail,.npf_quote,.npf_chat');
  });
  function sizeCompactReblogs() {
    compactReblogFlows.forEach(({ flow, text }) => {
      flow.classList.add('reblog-compact-flow');
      if (text.scrollWidth > text.clientWidth + 1 || text.scrollHeight > text.clientHeight + 1) flow.classList.remove('reblog-compact-flow');
    });
  }
"""+anchor
    if theme.count(anchor)!=1:raise ValueError('layout boundary changed')
    theme=theme.replace(anchor,new,1)
    theme=theme.replace('      placeFigures();\n      sizeCenteredFlows();','      placeFigures();\n      sizeCenteredFlows();\n      sizeCompactReblogs();',1)
    return theme

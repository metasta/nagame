  function reblogHasContent(body) {
    if (!body) return false;
    const copy = body.cloneNode(true);
    copy.querySelectorAll('script,style,link,meta,template,noscript').forEach(node => node.remove());
    return !!(copy.textContent.trim() || copy.querySelector('img,picture,figure,audio,video,iframe,embed,object,table,pre,hr'));
  }
  // The original legacy field stays inert unless native trail content is unavailable.
  // Hidden live markup would still load embedded players twice.
  document.querySelectorAll('.reblog-caption').forEach(caption => {
    const entries = [...caption.querySelectorAll(':scope > .reblog-trail > .reblog-entry')];
    const native = entries.some(entry => reblogHasContent(entry.querySelector(':scope > .reblog-body')));
    const source = caption.querySelector(':scope > template.reblog-fallback-source');
    if (!native && source) {
      const fallback = document.createElement('div');
      fallback.className = 'reblog-fallback';
      fallback.append(source.content);
      source.after(fallback);
    }
  });

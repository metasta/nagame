  document.querySelectorAll('.reblog-entry > .reblog-author').forEach(author => {
    const name = author.querySelector('.reblog-name');
    const link = author.querySelector('.reblog-author-link');
    if (name && link) link.append(name);
  });
  // Native trail metadata supplies provenance; do not parse ordinary quotations.
  document.querySelectorAll('.reblog-entry > .reblog-author .reblog-role').forEach(role => {
    role.textContent = role.closest('.reblog-entry').classList.contains('is-original') ? '\u539f\u6295\u7a3f' : '\u8ffd\u8a18';
  });
  document.querySelectorAll('.reblog-entry').forEach(entry => {
    const body = entry.querySelector(':scope > .reblog-body');
    if (body && !reblogHasContent(body)) entry.hidden = true;
  });

  // A legacy text title introduces the original author's prose in the same band.
  // Keep independent treatment when that original body is absent or starts with media.
  document.querySelectorAll('.post-content > .post-title').forEach(title => {
    const content = title.parentElement;
    const original = content.querySelector(':scope > .reblog-trail > .reblog-entry.is-original:not([hidden]) > .reblog-body');
    if (!original) return;
    const first = [...original.childNodes].find(node => {
      if (node.nodeType === Node.TEXT_NODE) return !!node.textContent.trim();
      return node.nodeType === Node.ELEMENT_NODE &&
        !node.matches('script,style,link,meta,template,noscript') &&
        (node.textContent.trim() || node.matches(mediaSelector) || hasMedia(node));
    });
    if (!first) return;
    if (first.nodeType === Node.ELEMENT_NODE &&
        (first.matches(mediaSelector + ', .reblog-trail') || hasMedia(first) || first.querySelector('.reblog-trail'))) return;
    original.prepend(title);
  });

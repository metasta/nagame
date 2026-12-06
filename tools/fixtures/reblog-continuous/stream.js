  // Join only theme-owned native trail wrappers. Source paragraphs, links and
  // media nodes move once; legacy blockquotes keep their original hierarchy.
  // Preserve the per-contribution audio heading rule before author labels enter
  // the shared text run. Two authors may each have one independent audio item.
  document.querySelectorAll('.reblog-body figure.npf-audio').forEach(figure => {
    const container = figure.parentElement;
    if (container.querySelectorAll('figure.npf-audio').length !== 1) return;
    let run = [];
    for (const node of container.childNodes) {
      if (node === figure) break;
      if (node.nodeType === Node.COMMENT_NODE) continue;
      const element = node.nodeType === Node.ELEMENT_NODE;
      if (element && node.matches('script, style, link, meta, template, noscript')) continue;
      if (element && (node.matches(mediaSelector + ', .reblog-trail') || hasMedia(node))) run = [];
      else run.push(node);
    }
    const meaningful = run.filter(node => node.nodeType === Node.ELEMENT_NODE || node.textContent.trim());
    if (meaningful.length !== 1 || meaningful[0].nodeType !== Node.ELEMENT_NODE ||
        !/^H[1-6]$/.test(meaningful[0].tagName) || meaningful[0].matches('.post-title')) return;
    const heading = meaningful[0];
    let caption = figure.querySelector(':scope > figcaption');
    if (!caption) {
      caption = document.createElement('figcaption');
      caption.className = 'audio-caption';
      figure.prepend(caption);
    }
    const title = caption.querySelector('.audio-details > .title');
    const normalise = value => value.trim().replace(/\s+/g, ' ');
    if (title && !title.querySelector('a, button, input, select, textarea') &&
        normalise(heading.textContent) === normalise(title.textContent)) title.hidden = true;
    heading.classList.add('audio-heading');
    caption.prepend(heading);
  });
  function appendReblogContribution(stream, entry) {
    const author = entry.querySelector(':scope > .reblog-author');
    const body = entry.querySelector(':scope > .reblog-body');
    if (!body) return;
    if (author) author.classList.add('reblog-stream-author');
    const nodes = [...body.childNodes];
    const append = (...items) => entry.parentElement === stream ? entry.before(...items) : stream.append(...items);
    const first = nodes.find(node => {
      if (node.nodeType === Node.TEXT_NODE) return !!node.textContent.trim();
      return node.nodeType === Node.ELEMENT_NODE && !node.hidden &&
        !node.matches('script, style, link, meta, template, noscript') &&
        (node.textContent.trim() || node.matches(mediaSelector + ', hr, br') || hasMedia(node));
    });
    // A media-first contribution keeps its author beside that medium. It must
    // not create a full-height column containing the author name alone.
    if (author && first?.nodeType === Node.ELEMENT_NODE && first.matches(mediaSelector) &&
        !first.matches('.reblog-trail')) {
      const credit = document.createElement('div');
      credit.className = 'reblog-credited-media';
      const item = document.createElement('div');
      item.className = 'media-block';
      credit.append(author, item);
      const index = nodes.indexOf(first);
      item.append(...nodes.slice(0, index + 1));
      append(credit, ...nodes.slice(index + 1));
    } else {
      append(...(author ? [author] : []), ...nodes);
    }
    entry.remove();
  }
  document.querySelectorAll('.reblog-trail').forEach(trail => {
    const entries = [...trail.children].filter(node => node.matches('.reblog-entry:not([hidden])'));
    if (!entries.length) return;
    if (!trail.closest('.reblog-caption')) {
      trail.classList.add('reblog-stream');
      entries.forEach(entry => appendReblogContribution(trail, entry));
      return;
    }
    // Short horizontal captions keep their accepted role and typography.
    // Adjacent reading-text contributions share one vertical text/media stream.
    let stream = null;
    entries.forEach(entry => {
      const body = entry.querySelector(':scope > .reblog-body');
      if (!body || !captionInfo(body)) { stream = null; return; }
      if (!stream) {
        stream = document.createElement('div');
        stream.className = 'reblog-stream reblog-reading-stream';
        entry.before(stream);
      }
      appendReblogContribution(stream, entry);
    });
  });

  // Text-only nested trails retain their wrapper and indentation, but belong
  // to the same native columns rather than a new full-width text flow.
  document.querySelectorAll('.reblog-stream .reblog-trail.reblog-stream').forEach(trail => {
    if (!hasMedia(trail) && !trail.querySelector('.text-flow, .typeset, .reblog-entry:not([hidden])')) {
      trail.classList.add('reblog-inline-trail');
    }
  });

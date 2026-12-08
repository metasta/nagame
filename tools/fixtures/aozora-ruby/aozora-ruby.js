/* Experimental subset: explicit Aozora ruby only; not production code. */
(() => {
  'use strict';
  const SKIP = 'ruby,rt,rp,pre,code,kbd,samp,script,style,textarea,button,input,select,option,svg,math,template,noscript,[contenteditable],.post-actions,.post-meta,.post-date,.reblog-author,.answer-person,.tmblr-alt-text-helper';
  const FORBIDDEN = /[\uFF5C\u300A\u300B\r\n\u2028\u2029]/u;

  function parseNotation(text) {
    if (!text.includes('\uFF5C')) return null;
    const parts = [];
    let cursor = 0;
    while (cursor < text.length) {
      const start = text.indexOf('\uFF5C', cursor);
      if (start < 0) { parts.push(text.slice(cursor)); break; }
      const open = text.indexOf('\u300A', start + 1);
      if (open < 0) return null;
      const base = text.slice(start + 1, open);
      if (!base.trim() || FORBIDDEN.test(base)) return null;
      const close = text.indexOf('\u300B', open + 1);
      if (close < 0) return null;
      const reading = text.slice(open + 1, close);
      if (!reading.trim() || FORBIDDEN.test(reading) || text[close + 1] === '\u300B') return null;
      if (start > cursor) parts.push(text.slice(cursor, start));
      parts.push({ base, reading });
      cursor = close + 1;
    }
    return parts;
  }

  function convert(scope) {
    const paragraphs = [];
    if (scope.nodeType === 1 && scope.matches('p')) paragraphs.push(scope);
    paragraphs.push(...scope.querySelectorAll('p'));
    let converted = 0;
    let changedParagraphs = 0;
    let invalidParagraphs = 0;
    paragraphs.forEach(paragraph => {
      if (paragraph.closest(SKIP) || !paragraph.textContent.includes('\uFF5C')) return;
      const document = paragraph.ownerDocument;
      const walker = document.createTreeWalker(paragraph, NodeFilter.SHOW_TEXT, {
        acceptNode(node) {
          return node.parentElement.closest(SKIP) || !node.nodeValue.includes('\uFF5C')
            ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
        }
      });
      const jobs = [];
      let node;
      let invalid = false;
      while ((node = walker.nextNode())) {
        const parts = parseNotation(node.nodeValue);
        if (!parts) { invalid = true; break; }
        jobs.push({ node, parts });
      }
      // No partial edits when a notation crosses markup or is incomplete.
      if (invalid) { invalidParagraphs += 1; return; }
      if (!jobs.length) return;
      jobs.forEach(job => {
        const fragment = document.createDocumentFragment();
        job.parts.forEach(part => {
          if (typeof part === 'string') fragment.append(document.createTextNode(part));
          else {
            const ruby = document.createElement('ruby');
            const rt = document.createElement('rt');
            ruby.append(document.createTextNode(part.base));
            rt.append(document.createTextNode(part.reading));
            ruby.append(rt);
            fragment.append(ruby);
            converted += 1;
          }
        });
        job.node.replaceWith(fragment);
      });
      changedParagraphs += 1;
    });
    return { converted, changedParagraphs, invalidParagraphs };
  }
  globalThis.NagameAozoraRubyPreview = Object.freeze({ parseNotation, convert });
})();

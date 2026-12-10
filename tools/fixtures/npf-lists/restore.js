  // Restore only complete original Text lists whose native items match raw NPF.
  // Source text and inline elements are never reconstructed from JSON or HTML.
  function npfListTag(block) {
    if (!block || block.type !== 'text') return '';
    if (block.subtype === 'unordered-list-item') return 'ul';
    if (block.subtype === 'ordered-list-item') return 'ol';
    return '';
  }
  function npfListRuns(content) {
    if (!Array.isArray(content)) return null;
    const runs = [];
    let current = null;
    for (const block of content) {
      const tag = npfListTag(block);
      if (!tag) { current = null; continue; }
      const level = block.indent_level === undefined ? 0 : block.indent_level;
      if (typeof block.text !== 'string' || !Number.isInteger(level) || level < 0 || level > 7) return null;
      if (!current) { current = []; runs.push(current); }
      current.push({ tag: tag, text: block.text, level: level });
    }
    return runs;
  }
  function npfListTree(items) {
    const roots = [];
    const stack = [];
    const last = [];
    let previous = 0;
    for (let index = 0; index < items.length; index++) {
      const item = items[index];
      const level = item.level;
      if (!Number.isInteger(level) || level < 0 || level > 7 ||
          (index === 0 && level !== 0) || level > previous + 1 ||
          (item.tag !== 'ul' && item.tag !== 'ol')) return null;
      stack.length = Math.min(stack.length, level + 1);
      last.length = Math.min(last.length, level + 1);
      let list = stack[level];
      if (!list || list.tag !== item.tag) {
        list = { tag: item.tag, items: [] };
        if (level === 0) roots.push(list);
        else {
          if (!last[level - 1]) return null;
          last[level - 1].children.push(list);
        }
        stack[level] = list;
      }
      const entry = { index: index, children: [] };
      list.items.push(entry);
      last[level] = entry;
      stack.length = level + 1;
      last.length = level + 1;
      previous = level;
    }
    return roots;
  }
  function npfListText(node) {
    if (node.nodeType === 3) return node.data;
    if (node.nodeType !== 1) return '';
    if (node.tagName === 'BR') return String.fromCharCode(10);
    let text = '';
    for (const child of node.childNodes) {
      if (child.nodeType === 1 && (child.tagName === 'UL' || child.tagName === 'OL')) continue;
      text += npfListText(child);
    }
    return text;
  }
  function restoreNpfListHierarchy(container, content) {
    if (!container || !container.matches('.post-content') ||
        container.querySelector(':scope > .answer-block, :scope > .reblog-trail')) return null;
    const runs = npfListRuns(content);
    if (!runs || !runs.length) return null;
    const groups = [];
    let current = null;
    for (const node of container.childNodes) {
      if (node.nodeType === 3 && !node.data.trim()) continue;
      if (node.nodeType === 1 && (node.tagName === 'UL' || node.tagName === 'OL')) {
        if (!current) { current = []; groups.push(current); }
        current.push(node);
      } else current = null;
    }
    // A listing may omit or cut a list. Never align a partial DOM to a full run.
    if (groups.length !== runs.length) return null;
    const plans = [];
    const newline = String.fromCharCode(10);
    const normalise = text => text.split(String.fromCharCode(13, 10)).join(newline).split(String.fromCharCode(13)).join(newline);
    for (let index = 0; index < groups.length; index++) {
      const lists = groups[index];
      const items = [];
      for (const list of lists) {
        // Preserve pre-existing nesting and any explicit attributes/counters.
        if (list.attributes.length || list.querySelector('ul, ol')) return 0;
        for (const child of list.childNodes) {
          if (child.nodeType === 3 && !child.data.trim()) continue;
          if (child.nodeType !== 1 || child.tagName !== 'LI' ||
              child.querySelector('script,style,template,figure,picture,img,video,audio,iframe,embed,object,pre,table,button,input,select,textarea')) return null;
          items.push({ node: child, tag: list.tagName.toLowerCase() });
        }
      }
      const expected = runs[index];
      if (items.length !== expected.length || items.some((item, number) =>
          item.tag !== expected[number].tag || normalise(npfListText(item.node)) !== normalise(expected[number].text))) return null;
      const tree = npfListTree(expected);
      if (!tree) return null;
      if (expected.some(item => item.level > 0)) plans.push({ lists: lists, items: items, tree: tree });
    }
    // All comparisons finish before the first original LI changes its parent.
    for (const plan of plans) {
      const document = container.ownerDocument;
      const fragment = document.createDocumentFragment();
      const append = (model, target) => {
        const list = document.createElement(model.tag);
        for (const entry of model.items) {
          const item = plan.items[entry.index].node;
          list.append(item);
          entry.children.forEach(child => append(child, item));
        }
        target.append(list);
      };
      plan.tree.forEach(list => append(list, fragment));
      plan.lists[0].before(fragment);
      plan.lists.forEach(list => list.remove());
    }
    return plans.length;
  }
  function restoreNpfListSources() {
    let changed = 0;
    document.querySelectorAll('article.post > template.npf-list-source[data-npf]').forEach(source => {
      const content = source.parentElement.querySelector(':scope > .post-layout > .post-reading > .post-content');
      if (!content || !content.querySelector(':scope > ul, :scope > ol')) return;
      try {
        const data = JSON.parse(decodeURIComponent(source.getAttribute('data-npf') || ''));
        if (!data || !Array.isArray(data.content) || !Array.isArray(data.trail) || data.trail.length) return;
        if (data.layout !== undefined && !Array.isArray(data.layout)) return;
        const rows = Array.isArray(data.layout) ? data.layout.filter(layout => layout && layout.type === 'rows') : [];
        if (rows.length > 1) return;
        if (rows.length === 1) {
          if (!Array.isArray(rows[0].display)) return;
          const order = [];
          for (const row of rows[0].display) {
            if (!row || !Array.isArray(row.blocks)) return;
            for (const index of row.blocks) {
              if (!Number.isInteger(index) || index < 0) return;
              order.push(index);
            }
          }
          if (order.length !== data.content.length || order.some((index, number) => index !== number)) return;
        }
        const fullRuns = npfListRuns(data.content);
        if (!fullRuns || fullRuns.some(run => !npfListTree(run))) return;
        const candidates = [data.content];
        // Only an explicit, unambiguous official inclusive cut can add a prefix.
        if (rows.length === 1 && Number.isInteger(rows[0].truncate_after) &&
            rows[0].truncate_after >= 0 && rows[0].truncate_after < data.content.length - 1) {
          candidates.push(data.content.slice(0, rows[0].truncate_after + 1));
        }
        for (const candidate of candidates) {
          const result = restoreNpfListHierarchy(content, candidate);
          if (result !== null) { changed += result; break; }
        }
      } catch (error) { /* Invalid or unavailable metadata leaves native HTML intact. */ }
    });
    return changed;
  }
  restoreNpfListSources();

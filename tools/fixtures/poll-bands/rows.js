  // Captionless polls are bounded cells in right-to-left rows. A tall panel
  // increases its row height without changing the prose's vertical line length.
  function placePollRows(group) {
    const width = group.container.clientWidth;
    const state = group.pollRows || (group.pollRows = { rows: [] });
    group.parts.forEach(part => {
      if (part.kind === 'text') {
        part.nodes.forEach(node => part.text.append(node));
        part.flow.hidden = false;
        part.flow.classList.remove('ends-reading', 'poll-band-cell');
        part.flow.style.removeProperty('width');
        part.flow.style.removeProperty('margin-right');
        part.text.style.removeProperty('width');
        part.text.style.removeProperty('max-width');
        part.text.style.removeProperty('column-width');
        part.active = true;
      } else if (part.kind === 'poll') {
        part.block.append(part.poll);
        part.block.hidden = false;
        part.inset.remove();
        part.block.classList.remove('poll-band-cell');
        part.block.style.removeProperty('width');
        part.block.style.removeProperty('margin-right');
      }
    });
    // Keep media barriers in their original parents: moving a live iframe would
    // reload it. Restore prose/polls before each fixed boundary instead.
    const anchors = new Map();
    let restoreAnchor = null;
    for (let i = group.parts.length - 1; i >= 0; i--) {
      const part = group.parts[i];
      if (part.kind === 'barrier') {
        restoreAnchor = part.block || part.node;
      } else {
        anchors.set(part, restoreAnchor);
        const node = part.kind === 'text' ? part.flow : part.block;
        group.container.insertBefore(node, restoreAnchor);
        restoreAnchor = node;
      }
    }
    // Row insertion uses the next fixed barrier, not another movable cell.
    let nextBarrier = null;
    for (let i = group.parts.length - 1; i >= 0; i--) {
      const part = group.parts[i];
      if (part.kind === 'barrier') nextBarrier = part.block || part.node;
      else anchors.set(part, nextBarrier);
    }
    state.rows.forEach(row => row.remove());
    let row = null;
    let used = 0;
    let rowIndex = -1;
    let lastKind = null;
    let insertionAnchor = null;
    function cellGap(kind) {
      if (!row || !row.children.length) return 0;
      if (lastKind === 'poll' && kind === 'poll') return 48;
      if (lastKind === 'text' && kind === 'text') return 12;
      return 24;
    }
    function beginRow() {
      rowIndex++;
      row = state.rows[rowIndex];
      if (!row) {
        row = document.createElement('div');
        row.className = 'poll-band';
        state.rows.push(row);
      }
      row.replaceChildren();
      row.dataset.bandIndex = String(rowIndex);
      group.container.insertBefore(row, insertionAnchor);
      used = 0;
      lastKind = null;
    }
    function addCell(node, cellWidth, kind) {
      if (!row) beginRow();
      const gap = cellGap(kind);
      node.classList.add('poll-band-cell');
      node.style.width = cellWidth + 'px';
      node.style.marginRight = gap + 'px';
      row.append(node);
      used += gap + cellWidth;
      lastKind = kind;
    }
    function naturalTextWidth(part) {
      part.flow.style.width = width + 'px';
      part.text.style.width = 'max-content';
      part.text.style.maxWidth = 'none';
      part.text.style.columnWidth = 'auto';
      const natural = Math.ceil(part.text.getBoundingClientRect().width);
      part.text.style.removeProperty('width');
      part.text.style.removeProperty('max-width');
      part.text.style.removeProperty('column-width');
      return Math.max(1, natural);
    }
    for (const part of group.parts) {
      insertionAnchor = anchors.get(part) || null;
      if (part.kind === 'text') {
        const natural = naturalTextWidth(part);
        const gap = cellGap('text');
        let available = row ? width - used - gap : width;
        const pitch = parseFloat(getComputedStyle(part.text).lineHeight) || 30.4;
        // Do not turn a remaining sliver into an excessively narrow prose cell.
        if (row && (available < Math.min(natural, pitch * 3) ||
                    (lastKind !== 'poll' && natural > available))) {
          row = null;
          available = width;
        }
        addCell(part.flow, Math.min(natural, available), 'text');
        const lineLength = part.text.getBoundingClientRect().height;
        const actual = Math.ceil(Math.max(lineLength, part.text.scrollHeight)) + 2;
        part.flow.style.height = actual + 'px';
        part.flow.classList.add('is-paginated');
        // A following poll must come after all of a long prose cell, rather than
        // appearing beside its first band before the reader reaches its end.
        if (part.text.scrollHeight > lineLength + 1) row = null;
      } else if (part.kind === 'poll') {
        const poll = part.poll;
        const base = Math.min(550, width);
        const gap = cellGap('poll');
        let available = row ? Math.max(0, width - used - gap) : width;
        let candidate = Math.min(base, available);
        let ratio = base > 50 ? Math.max(0, candidate - 50) / (base - 50) : 0;
        let reason = row ? 'same-row' : 'row-start';
        if (row && ratio <= .8 + .000001) {
          row = null;
          available = width;
          candidate = base;
          ratio = 1;
          reason = 'next-row';
        }
        addCell(part.block, candidate, 'poll');
        poll.dataset.placement = 'inband';
        poll.dataset.reason = reason;
        poll.dataset.baseWidth = base.toFixed(2);
        poll.dataset.availableWidth = available.toFixed(2);
        poll.dataset.widthReduction = ((1 - ratio) * 100).toFixed(3);
        poll.dataset.naturalHeight = poll.getBoundingClientRect().height.toFixed(2);
        poll.dataset.bandIndex = String(rowIndex);
      } else {
        row = null;
        lastKind = null;
      }
    }
    const visible = [...group.container.children].filter(node => !node.hidden);
    visible.forEach(node => node.classList.remove('poll-last-part'));
    visible.at(-1)?.classList.add('poll-last-part');
  }

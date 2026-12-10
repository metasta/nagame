  // Captionless polls are bounded cells in right-to-left rows. A tall panel
  // increases its row height without changing the prose's vertical line length.
  function placePollRows(group) {
    const width = group.container.clientWidth;
    const state = group.pollRows || (group.pollRows = { rows: [] });
    const isBody = part => part?.kind === 'text' &&
      !part.flow.classList.contains('read-more-flow') &&
      part.nodes.some(node => node.textContent.trim());
    group.parts.forEach((part, i) => {
      if (part.kind === 'poll') {
        part.noBodyNeighbours = !isBody(group.parts[i - 1]) && !isBody(group.parts[i + 1]);
      }
    });
    const fixed = part => part.kind === 'barrier' || part.kind === 'gallery' ||
      (part.kind === 'poll' && part.noBodyNeighbours);
    group.parts.forEach(part => {
      if (part.kind === 'text') {
        part.nodes.forEach(node => part.text.append(node));
        part.flow.hidden = false;
        part.flow.classList.remove('ends-reading', 'poll-band-cell', 'poll-prefix-flow', 'poll-tail-cell', 'poll-side-flow');
        part.flow.style.removeProperty('width');
        part.flow.style.removeProperty('margin-right');
        part.text.style.removeProperty('width');
        part.text.style.removeProperty('max-width');
        part.text.style.removeProperty('column-width');
        part.text.style.removeProperty('column-count');
        part.text.style.removeProperty('height');
        ['position', 'top', 'right'].forEach(name => part.flow.style.removeProperty(name));
        delete part.flow.dataset.tailTop;
        delete part.flow.dataset.tailUsed;
        delete part.flow.dataset.sideBands;
        part.sideCandidate = null;
        part.active = true;
      } else if (part.kind === 'poll') {
        part.block.append(part.poll);
        part.block.hidden = false;
        part.inset.remove();
        part.block.classList.remove('poll-band-cell', 'poll-tail-cell');
        part.block.style.removeProperty('width');
        part.block.style.removeProperty('margin-right');
        ['position', 'top', 'right'].forEach(name => part.block.style.removeProperty(name));
        if (part.noBodyNeighbours) {
          part.poll.dataset.placement = 'independent';
          part.poll.dataset.reason = 'no-body-neighbours';
          ['baseWidth', 'availableWidth', 'widthReduction', 'naturalHeight', 'bandIndex'].forEach(key => delete part.poll.dataset[key]);
        }
      }
    });
    // Keep media barriers in their original parents: moving a live iframe would
    // reload it. Restore prose/polls before each fixed boundary instead.
    const anchors = new Map();
    let restoreAnchor = null;
    for (let i = group.parts.length - 1; i >= 0; i--) {
      const part = group.parts[i];
      if (fixed(part)) {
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
      if (fixed(part)) nextBarrier = part.block || part.node;
      else anchors.set(part, nextBarrier);
    }
    state.rows.forEach(row => row.remove());
    // Measure each panel at its normal width. Side prose keeps its glyph line
    // length, but may reserve two or more native multicol bands beside it.
    group.parts.forEach(part => {
      if (part.kind !== 'poll') return;
      const base = Math.min(550, width);
      part.block.style.width = base + 'px';
      part.sideLineLength = parseFloat(getComputedStyle(part.poll).minHeight) || 416;
      part.sideBands = part.noBodyNeighbours ? 1 : Math.max(1,
        Math.floor((part.poll.getBoundingClientRect().height + .001) / part.sideLineLength));
      part.poll.dataset.sideBands = String(part.sideBands);
      part.block.style.removeProperty('width');
    });
    let row = null;
    let used = 0;
    let rowIndex = -1;
    let lastKind = null;
    let insertionAnchor = null;
    let prefixFlow = null;
    let tailTop = 0;
    function adjustRowHeight() {
      if (!row || !prefixFlow) return;
      const height = Math.max(...[...row.children].map(cell =>
        (parseFloat(cell.style.top) || 0) + cell.getBoundingClientRect().height));
      row.style.height = Math.ceil(height) + 'px';
    }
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
      row.classList.remove('poll-prefix-band');
      row.style.removeProperty('height');
      delete row.dataset.tailTop;
      row.dataset.bandIndex = String(rowIndex);
      group.container.insertBefore(row, insertionAnchor);
      used = 0;
      lastKind = null;
      prefixFlow = null;
      tailTop = 0;
    }
    function addCell(node, cellWidth, kind) {
      if (!row) beginRow();
      const gap = cellGap(kind);
      node.classList.add('poll-band-cell');
      node.style.width = cellWidth + 'px';
      node.style.marginRight = gap + 'px';
      if (prefixFlow && node !== prefixFlow) {
        node.classList.add('poll-tail-cell');
        node.style.position = 'absolute';
        node.style.top = tailTop + 'px';
        node.style.right = used + gap + 'px';
        node.style.marginRight = '0';
      }
      row.append(node);
      used += gap + cellWidth;
      lastKind = kind;
      adjustRowHeight();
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
    function sideCandidate(part, bands) {
      if (bands < 2 || part.flow.matches('.heading-flow, .read-more-flow')) return null;
      const text = part.text;
      const line = text.getBoundingClientRect().height;
      const style = getComputedStyle(text);
      const gap = parseFloat(style.columnGap) || 0;
      const extent = bands * line + (bands - 1) * gap;
      const natural = naturalTextWidth(part);
      text.style.height = extent + 'px';
      text.style.columnCount = String(bands);
      text.style.columnWidth = line + 'px';
      const fits = candidate => {
        part.flow.style.width = candidate + 'px';
        return text.scrollHeight <= extent + 1 && text.scrollWidth <= text.clientWidth + 1;
      };
      let high = Math.min(width, natural);
      let low = Math.min(high, Math.ceil(parseFloat(style.lineHeight) || 30.4));
      let result = null;
      if (fits(high)) {
        for (let pass = 0; pass < 10; pass++) {
          const middle = (low + high) / 2;
          if (fits(middle)) high = middle;
          else low = middle;
        }
        const candidate = Math.min(width, Math.ceil(high) + 1);
        if (fits(candidate)) result = { bands, line, extent, width: candidate };
      }
      part.flow.style.width = width + 'px';
      text.style.removeProperty('height');
      text.style.removeProperty('column-count');
      text.style.removeProperty('column-width');
      return result;
    }
    for (let partIndex = 0; partIndex < group.parts.length; partIndex++) {
      const part = group.parts[partIndex];
      insertionAnchor = anchors.get(part) || null;
      if (fixed(part)) {
        row = null;
        lastKind = null;
        prefixFlow = null;
      } else if (part.kind === 'text') {
        let natural = naturalTextWidth(part);
        const gap = cellGap('text');
        let available = row ? width - used - gap : width;
        const pitch = parseFloat(getComputedStyle(part.text).lineHeight) || 30.4;
        const previous = group.parts[partIndex - 1];
        const next = group.parts[partIndex + 1];
        const previousBands = previous?.kind === 'poll' && !previous.noBodyNeighbours ? previous.sideBands : 1;
        const nextBands = next?.kind === 'poll' && !next.noBodyNeighbours ? next.sideBands : 1;
        const requested = Math.max(previousBands || 1, nextBands || 1);
        const side = isBody(part) ? sideCandidate(part, requested) : null;
        const besidePrevious = row && lastKind === 'poll' && previousBands > 1 && side && side.width <= available;
        const besideNext = nextBands > 1 && side && side.width + 24 + Math.min(550, width) <= available;
        if (side && (besidePrevious || besideNext)) {
          natural = side.width;
          part.text.style.height = side.extent + 'px';
          part.text.style.columnCount = String(side.bands);
          part.text.style.columnWidth = side.line + 'px';
          part.flow.classList.add('poll-side-flow');
          part.flow.dataset.sideBands = String(side.bands);
        }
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
        adjustRowHeight();
        if (part.text.scrollHeight > lineLength + 1) {
          // The original multicol text remains intact. Only its final band's
          // unused space receives sibling cells; following text is never merged
          // into this multicol container beneath a tall panel.
          if (row.children.length === 1 && Math.abs(part.flow.clientWidth - width) <= 1) {
            const cursor = part.pollTailCursor || (part.pollTailCursor = document.createElement('span'));
            cursor.className = 'npf-cursor';
            cursor.setAttribute('aria-hidden', 'true');
            part.text.append(cursor);
            const origin = part.text.getBoundingClientRect();
            const end = cursor.getBoundingClientRect();
            const offset = end.top - origin.top;
            const remaining = Math.max(0, Math.min(width, end.left - origin.left));
            cursor.remove();
            if (offset + lineLength <= part.text.scrollHeight + 1) {
              prefixFlow = part.flow;
              tailTop = offset;
              row.classList.add('poll-prefix-band');
              prefixFlow.classList.add('poll-prefix-flow');
              row.dataset.tailTop = tailTop.toFixed(2);
              prefixFlow.dataset.tailTop = tailTop.toFixed(2);
              prefixFlow.dataset.tailUsed = (width - remaining).toFixed(2);
              used = width - remaining;
              lastKind = 'text';
              adjustRowHeight();
            } else row = null;
          } else row = null;
        }
      } else if (part.kind === 'poll') {
        const poll = part.poll;
        const base = Math.min(550, width);
        const gap = cellGap('poll');
        let available = row ? Math.max(0, width - used - gap) : width;
        let candidate = Math.min(base, available);
        let ratio = base > 50 ? Math.max(0, candidate - 50) / (base - 50) : 0;
        let reason = row ? (prefixFlow ? 'final-band' : 'same-row') : 'row-start';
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
        part.sideBands = Math.max(1, Math.floor((poll.getBoundingClientRect().height + .001) / part.sideLineLength));
        poll.dataset.sideBands = String(part.sideBands);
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

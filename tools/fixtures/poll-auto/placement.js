  function placePoll(part, active) {
    const poll = part.poll;
    poll.dataset.placement = 'independent';
    poll.dataset.reason = 'no-previous-text';
    delete poll.dataset.widthReduction;
    delete poll.dataset.naturalHeight;
    if (document.body.dataset.pollMode !== 'auto') {
      poll.dataset.reason = 'comparison-independent';
      return false;
    }
    if (!active || active.flow.classList.contains('heading-flow')) return false;
    const text = active.text;
    const textRect = text.getBoundingClientRect();
    const base = Math.min(550, text.clientWidth);
    text.append(part.cursor);
    const cursorRect = part.cursor.getBoundingClientRect();
    const remaining = Math.max(0, Math.min(text.clientWidth, cursorRect.left - textRect.left));
    const available = Math.max(0, remaining - 48 - 2);
    const width = Math.min(base, available);
    // As with images, compare content widths; fixed frame insets do not scale.
    const ratio = base > 50 ? Math.max(0, width - 50) / (base - 50) : 0;
    part.cursor.remove();
    poll.dataset.baseWidth = base.toFixed(2);
    poll.dataset.availableWidth = available.toFixed(2);
    poll.dataset.widthReduction = ((1 - ratio) * 100).toFixed(3);
    if (ratio <= .8 + .000001 || width <= 50) {
      poll.dataset.reason = 'too-narrow';
      return false;
    }
    // Measure the original controls after reflow; never transform or duplicate them.
    poll.style.setProperty('--poll-measure-width', width + 'px');
    poll.classList.add('poll-measuring');
    const height = poll.getBoundingClientRect().height;
    const fitsHeight = height <= textRect.height + 1 &&
      poll.scrollWidth <= poll.clientWidth + 1 &&
      poll.scrollHeight <= poll.clientHeight + 1;
    poll.classList.remove('poll-measuring');
    poll.style.removeProperty('--poll-measure-width');
    poll.dataset.naturalHeight = height.toFixed(2);
    if (!fitsHeight) {
      poll.dataset.reason = 'too-tall';
      return false;
    }
    part.inset.style.setProperty('--figure-width', width + 'px');
    part.inset.append(poll);
    text.append(part.inset);
    const rects = [...part.inset.getClientRects()];
    const actual = part.inset.getBoundingClientRect();
    const fits = rects.length === 1 && Math.abs(actual.top - cursorRect.top) <= 1 &&
      actual.left >= textRect.left + 23 && actual.right <= cursorRect.left - 23 &&
      actual.height <= textRect.height + 1 &&
      poll.scrollWidth <= poll.clientWidth + 1 && poll.scrollHeight <= poll.clientHeight + 1;
    if (fits) {
      part.block.hidden = true;
      poll.dataset.placement = 'inband';
      poll.dataset.reason = 'fits';
      return true;
    }
    part.block.append(poll);
    part.inset.remove();
    poll.dataset.reason = 'fragmentation';
    return false;
  }

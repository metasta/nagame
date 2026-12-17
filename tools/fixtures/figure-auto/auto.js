(() => {
  'use strict';
  const content = document.querySelector('.post-content');
  const source = [...content.childNodes].map(node => node.cloneNode(true));
  let sequence = 0;
  source.forEach(node => {
    if (node.nodeType === Node.ELEMENT_NODE) node.dataset.autoSequence = String(sequence++);
  });
  const expectedOrder = source.filter(node => node.nodeType === Node.ELEMENT_NODE).map(node => node.dataset.autoSequence).join(',');
  const expectedText = source.map(node => node.textContent).join('').replace(/\s+/g, '');
  const limit = document.getElementById('figure-limit');
  const mode = document.getElementById('figure-mode');
  const result = document.getElementById('figure-result');
  const calculation = document.getElementById('figure-calculation');
  const params = new URLSearchParams(location.search);
  if (params.has('limit')) limit.value = String(Math.max(0, Math.min(50, Number(params.get('limit')) || 0)));
  if (params.get('mode') === 'independent') mode.value = 'independent';
  let scheduled = false;
  let lastWidth = 0;
  let rendering = false;
  const decisions = [];

  function ratio(image) {
    const anchor = image.closest('[data-big-photo-width][data-big-photo-height]');
    const width = Number(anchor?.dataset.bigPhotoWidth) || Number(image.getAttribute('width')) || image.naturalWidth;
    const height = Number(anchor?.dataset.bigPhotoHeight) || Number(image.getAttribute('height')) || image.naturalHeight;
    return width > 0 && height > 0 ? width / height : 1;
  }
  function makeFlow() {
    const flow = document.createElement('div');
    flow.className = 'text-flow is-paginated';
    const text = document.createElement('div');
    text.className = 'typeset';
    flow.append(text);
    content.append(flow);
    return { flow, text };
  }
  function reserve(flow) {
    if (!flow) return;
    flow.flow.style.height = Math.ceil(Math.max(flow.text.getBoundingClientRect().height, flow.text.scrollHeight)) + 2 + 'px';
  }
  function normalDimensions(gallery, lineLength, width) {
    const rows = [...gallery.querySelectorAll(':scope > .npf_row')].map(row => {
      const images = [...row.querySelectorAll('img')];
      return { count: images.length, total: images.reduce((sum, image) => sum + ratio(image), 0) };
    });
    // The theme uses 24px padding, 1px border and 8px fixed image/row gaps.
    // Calculate an equal scale for image dimensions, retaining those spaces.
    const frameSpace = 50;
    const maximumRow = Math.min(500, Math.max(1, width - frameSpace));
    const fixedGaps = rows.map(row => Math.max(0, row.count - 1) * 8);
    const coefficients = rows.map((row, index) => (maximumRow - fixedGaps[index]) / row.total);
    const baseHeight = coefficients.reduce((sum, height) => sum + height, 0);
    const usableHeight = Math.max(1, lineLength - frameSpace - Math.max(0, rows.length - 1) * 8);
    const baseScale = Math.min(1, usableHeight / baseHeight);
    const widths = rows.map((row, index) => (maximumRow - fixedGaps[index]) * baseScale);
    return {
      frameSpace, rows, fixedGaps, imageWidths: widths,
      rowWidths: widths.map((value, index) => value + fixedGaps[index]),
      baseScale, imageHeight: baseHeight * baseScale
    };
  }
  function addIndependent(gallery) {
    const block = document.createElement('div');
    block.className = 'media-block';
    block.append(gallery);
    content.append(block);
  }
  function rectangles() {
    const rects = [];
    content.querySelectorAll('p, h2').forEach(paragraph => {
      const walker = document.createTreeWalker(paragraph, NodeFilter.SHOW_TEXT);
      let node;
      while ((node = walker.nextNode())) {
        const range = document.createRange();
        range.selectNodeContents(node);
        rects.push(...range.getClientRects());
      }
    });
    return rects.filter(rect => rect.width > 0 && rect.height > 0);
  }
  function diagnostics() {
    const textRects = rectangles();
    const overlapCount = [...content.querySelectorAll('.npf-gallery')].reduce((count, gallery) => {
      const frame = gallery.getBoundingClientRect();
      return count + textRects.filter(rect => Math.min(rect.right, frame.right) - Math.max(rect.left, frame.left) > .5 && Math.min(rect.bottom, frame.bottom) - Math.max(rect.top, frame.top) > .5).length;
    }, 0);
    const order = [...content.querySelectorAll('[data-auto-sequence]')].map(node => node.dataset.autoSequence).join(',');
    const text = content.textContent.replace(/\s+/g, '');
    const images = [...content.querySelectorAll('img')].map(image => {
      const rect = image.getBoundingClientRect();
      return { width: rect.width, height: rect.height, ratio: ratio(image), loaded: image.complete && image.naturalWidth > 0 };
    });
    const faces = [];
    if (document.fonts) document.fonts.forEach(face => faces.push({family:face.family,status:face.status}));
    document.documentElement.dataset.autoMetrics = JSON.stringify({
      width: innerWidth, height: innerHeight, postWidth: content.clientWidth,
      limit: Number(limit.value), mode: mode.value, decisions, overlapCount,
      overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
      sameText: text === expectedText, sameOrder: order === expectedOrder, images, faces,
      independentSpacing: [...content.querySelectorAll(':scope > .media-block')].map(block => ({
        marginAfter: getComputedStyle(block).marginBottom,
        frameMinHeight: getComputedStyle(block.firstElementChild).minHeight,
        marginBefore: block.previousElementSibling ? getComputedStyle(block.previousElementSibling).marginBottom : null
      }))
    });
  }
  function render() {
    if (rendering) return;
    rendering = true;
    decisions.length = 0;
    content.replaceChildren();
    let current = null;
    const flows = [];
    function ensureFlow() {
      if (!current) { current = makeFlow(); flows.push(current); }
      return current;
    }
    for (const original of source) {
      const node = original.cloneNode(true);
      if (node.nodeType !== Node.ELEMENT_NODE) {
        if (node.textContent.trim()) ensureFlow().text.append(node);
        else if (current) current.text.append(node);
        continue;
      }
      if (!node.matches('.npf-gallery')) {
        ensureFlow().text.append(node);
        continue;
      }
      const previous = current;
      const probeFlow = previous || ensureFlow();
      const lineLength = probeFlow.text.getBoundingClientRect().height;
      const dimensions = normalDimensions(node, lineLength, content.clientWidth);
      const cursor = document.createElement('span');
      cursor.className = 'auto-cursor';
      cursor.setAttribute('aria-hidden', 'true');
      probeFlow.text.append(cursor);
      const cursorRect = cursor.getBoundingClientRect();
      const textRect = probeFlow.text.getBoundingClientRect();
      const remaining = Math.max(0, Math.min(content.clientWidth, cursorRect.left - textRect.left));
      // Both 24px prose gaps and all frame/image gaps retain their normal size.
      const frameAvailable = Math.max(0, remaining - 48 - 2);
      const scales = dimensions.rows.map((row, index) => (frameAvailable - dimensions.frameSpace - dimensions.fixedGaps[index]) / dimensions.imageWidths[index]);
      const scale = Math.max(0, Math.min(1, ...scales));
      const reduction = (1 - scale) * 100;
      const rowWidths = dimensions.imageWidths.map((width, index) => width * scale + dimensions.fixedGaps[index]);
      const frameWidth = Math.max(...rowWidths) + dimensions.frameSpace;
      const decision = { placement: 'independent', remaining, frameAvailable, referenceWidth: Math.max(...dimensions.rowWidths) + dimensions.frameSpace, lineLength, reduction, scale, frameWidth };
      let accepted = !!previous && mode.value === 'auto' && reduction + .0001 < Number(limit.value) && frameAvailable > dimensions.frameSpace;
      cursor.remove();
      if (accepted) {
        const inset = document.createElement('div');
        inset.className = 'auto-inband';
        inset.style.setProperty('--auto-frame-width', frameWidth + 'px');
        inset.append(node);
        previous.text.append(inset);
        node.querySelectorAll(':scope > .npf_row').forEach((row, index) => row.style.width = rowWidths[index] + 'px');
        const rects = [...inset.getClientRects()];
        const actual = inset.getBoundingClientRect();
        const fits = rects.length === 1 && Math.abs(actual.top - cursorRect.top) <= 1 && actual.left >= textRect.left + 23 && actual.right <= cursorRect.left - 23 && actual.height <= lineLength + 1;
        if (fits) {
          decision.placement = 'inband';
          decision.frameTop = actual.top - textRect.top;
          decision.actualWidth = actual.width;
        } else {
          accepted = false;
          decision.reason = '実際の配置が同じ段に収まらない';
          node.querySelectorAll(':scope > .npf_row').forEach(row => row.style.removeProperty('width'));
          inset.remove();
        }
      }
      if (!accepted) {
        reserve(current);
        if (!previous) { probeFlow.flow.remove(); flows.splice(flows.indexOf(probeFlow), 1); }
        current = null;
        addIndependent(node);
        if (!decision.reason) decision.reason = mode.value === 'independent' ? '独立配置との比較' : !previous ? '直前に本文がない' : '必要な縮小率が設定値以上';
      }
      decisions.push(decision);
    }
    flows.forEach(reserve);
    const decision = decisions[0];
    document.getElementById('figure-limit-value').textContent = limit.value + '%';
    if (decision) {
      const independentReason = mode.value === 'independent' ? ''
        : Number(limit.value) === 0 ? ' 0%の設定では、すべて独立配置になります。'
        : decision.scale < .01 ? ' 枠と間隔を保って画像を置ける幅が残っていません。'
        : decision.reason === '実際の配置が同じ段に収まらない' ? ' 図版枠が同じ段に収まらないためです。'
        : ' 本文内に置くには' + decision.reduction.toFixed(1) + '%の縮小が必要です。';
      result.textContent = decision.placement === 'inband'
        ? '本文内に配置しました。' + (decision.reduction < .05 ? ' 縮小せずに収まります。' : ' 基準の大きさから' + decision.reduction.toFixed(1) + '%縮小しています。')
        : '次の段に独立配置しました。' + independentReason;
      calculation.textContent = '本文の左の残り幅：' + Math.round(decision.remaining) + 'px\n' +
        '間隔を除いた図版枠の幅：' + Math.round(decision.frameAvailable) + 'px\n' +
        '基準の図版枠：幅' + Math.round(decision.referenceWidth) + 'px／段の高さ' + Math.round(decision.lineLength) + 'px\n' +
        '必要な画像の縮小率：' + decision.reduction.toFixed(1) + '%（枠や画像間隔は固定）';
    }
    lastWidth = content.clientWidth;
    rendering = false;
    requestAnimationFrame(diagnostics);
  }
  function schedule() {
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(() => { scheduled = false; render(); });
  }
  function controlsChanged() {
    document.getElementById('figure-limit-value').textContent = limit.value + '%';
    const query = new URLSearchParams({limit:limit.value, mode:mode.value});
    try { history.replaceState(null, '', location.pathname + '?' + query); } catch (_) { /* file URL remains usable */ }
    document.querySelectorAll('.figure-variants a').forEach(link => {
      const url = new URL(link.href);
      url.search = query.toString();
      link.href = url.href;
    });
    schedule();
  }
  limit.addEventListener('input', controlsChanged);
  mode.addEventListener('change', controlsChanged);
  window.addEventListener('resize', schedule, {passive:true});
  if ('ResizeObserver' in window) new ResizeObserver(() => { if (Math.abs(content.clientWidth - lastWidth) > 1) schedule(); }).observe(content);
  if (document.fonts) { document.fonts.ready.then(schedule); document.fonts.addEventListener('loadingdone', schedule); }
  controlsChanged();
})();

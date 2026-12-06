"""Local prototype: original reblog images participate in the prose columns."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
MARKER='Original reblog image cells prototype.'
PREPARE=r'''
  const speakerOriginalCells = [];
  function originalImageOnly(node) {
    return node && !!node.querySelector('img') && !node.querySelector('video,audio,iframe,embed,object,pre,table');
  }
  function makeOriginalImageCell(node, shortCaption) {
    if (!originalImageOnly(node)) return null;
    const figures = node.matches('figure') ? [node] : [...node.querySelectorAll('figure')];
    // Unwrap only our generated single-image row, retaining the original figure.
    if (!node.matches('figure') && figures.length === 1 && figures[0].querySelector('figcaption')) {
      const figure = figures[0];
      node.before(figure);
      node.remove();
      node = figure;
    }
    let caption = node.matches('figure') ? node.querySelector(':scope > figcaption') : null;
    const longCaption = caption && captionInfo(caption);
    let cell;
    if (longCaption) {
      node.classList.add('speaker-original-figure');
      cell = document.createElement('div');
      node.prepend(cell);
      caption.classList.add('speaker-original-long-caption');
    } else if (node.matches('figure')) {
      cell = node;
    } else {
      cell = document.createElement('figure');
      node.before(cell);
      cell.append(node);
    }
    cell.classList.add('speaker-inband-media');
    const frame = document.createElement('div');
    frame.className = 'speaker-image-frame';
    if (cell === node) {
      [...node.childNodes].filter(child => child !== caption).forEach(child => frame.append(child));
      node.prepend(frame);
    } else if (longCaption) {
      [...node.childNodes].filter(child => child !== caption && child !== cell).forEach(child => frame.append(child));
      cell.append(frame);
    } else {
      frame.append(node);
      cell.append(frame);
    }
    if (shortCaption) {
      caption = document.createElement('figcaption');
      caption.append(...shortCaption.childNodes);
      cell.append(caption);
    }
    if (caption && !longCaption) caption.classList.add('speaker-original-short-caption');
    cell.dataset.placement = 'inband';
    speakerOriginalCells.push({cell, frame, caption: longCaption ? null : caption});
    return cell;
  }
  // Legacy Photo/Panorama/Photoset keeps the image outside its native caption.
  // Bring that original medium into the first native contribution before flattening.
  document.querySelectorAll('.post').forEach(post => {
    const content = post.querySelector('.post-content');
    const caption = post.querySelector('.post-caption.reblog-caption');
    const trail = caption?.querySelector(':scope > .reblog-trail');
    const original = trail?.querySelector(':scope > .reblog-entry.is-original');
    const body = original?.querySelector(':scope > .reblog-body');
    if (!content || !body || !trail) return;
    const media = [...content.children].find(node => node.matches('.legacy-media') && originalImageOnly(node));
    if (!media) return;
    const short = body.textContent.trim() && !captionInfo(body) ? body : null;
    const cell = makeOriginalImageCell(media, short);
    if (!cell) return;
    if (!short && body.childNodes.length) {
      const longCaption = document.createElement('div');
      longCaption.className = 'speaker-original-long-caption';
      longCaption.append(...body.childNodes);
      body.append(longCaption);
    }
    body.prepend(cell);
    content.append(trail);
    caption.hidden = true;
    post.classList.remove('post-media');
    post.classList.add('speaker-original-image-post');
  });
  // Modern image rows already belong to the source contribution.
  document.querySelectorAll('.reblog-entry.is-original > .reblog-body').forEach(body => {
    [...body.children].forEach(node => {
      if (node.matches('.speaker-inband-media,.speaker-original-figure') ||
          !node.matches('.npf-gallery,.npf_row,figure.tmblr-full') || !originalImageOnly(node)) return;
      makeOriginalImageCell(node, null);
    });
  });
'''
SIZE=r'''
  function sizeOriginalReblogImages() {
    speakerOriginalCells.forEach(({cell, frame, caption}) => {
      const container = cell.closest('.post-content');
      if (!container || !cell.isConnected) return;
      const line = cell.getBoundingClientRect().height;
      const maximum = Math.max(60, container.clientWidth - 62);
      const rows = [...frame.querySelectorAll('.photoset-row,.npf_row')];
      const groups = rows.length ? rows : [frame];
      const ratios = groups.map(row => [...row.querySelectorAll('img')].reduce((sum, image) => {
        const anchor = image.closest('[data-big-photo-width][data-big-photo-height]');
        const w = Number(anchor?.dataset.bigPhotoWidth) || Number(image.getAttribute('width')) || image.naturalWidth;
        const h = Number(anchor?.dataset.bigPhotoHeight) || Number(image.getAttribute('height')) || image.naturalHeight;
        return sum + (w > 0 && h > 0 ? w / h : 1);
      }, 0));
      const inverse = ratios.reduce((sum, ratio) => sum + 1 / Math.max(.01, ratio), 0);
      let width = Math.min(500, maximum);
      for (let pass=0; pass<3; pass++) {
        cell.style.width = width + 'px';
        const captionHeight = caption ? caption.getBoundingClientRect().height + 8 : 0;
        const imageHeight = Math.max(32, line - 50 - captionHeight - Math.max(0,groups.length-1)*8);
        width = Math.max(60, Math.min(500, maximum, imageHeight / inverse + 50));
      }
      cell.style.width = width + 'px';
      const captionHeight = caption ? caption.getBoundingClientRect().height + 8 : 0;
      const innerWidth = Math.max(10,width - 50);
      const naturalHeight = groups.reduce((sum,row,index) => {
        const count = row.querySelectorAll('img').length;
        return sum + Math.max(10,innerWidth - Math.max(0,count-1)*8) / Math.max(.01,ratios[index]);
      },0) + Math.max(0,groups.length-1)*8 + 50;
      frame.style.height = Math.max(50, Math.min(line - captionHeight,naturalHeight)) + 'px';
      groups.forEach((row,index) => {
        const images = [...row.querySelectorAll('img')];
        const rowHeight = Math.max(10,(innerWidth - Math.max(0,images.length-1)*8) / Math.max(.01,ratios[index]));
        images.forEach(image => {
          image.style.maxHeight = rowHeight + 'px';
          if (rows.length) { image.style.width='100%'; image.style.height='auto'; }
        });
      });
      if (caption) caption.style.textAlign = caption.getBoundingClientRect().height <= 23 ? 'center' : 'start';
    });
  }
'''
def replace_once(theme,old,new):
    if theme.count(old)!=1:raise ValueError('Original image prototype anchor changed: '+old[:90])
    return theme.replace(old,new,1)
def transform(theme):
    if MARKER in theme:return theme
    anchor="  document.querySelectorAll('.reblog-entry').forEach(entry => {\n    const body = entry.querySelector(':scope > .reblog-body');"
    theme=replace_once(theme,anchor,PREPARE+'\n'+anchor)
    anchor="      const trail = element && node.matches('.reblog-trail:not(.reblog-inline-trail)');"
    theme=replace_once(theme,anchor,"      if (element && node.matches('.speaker-inband-media,.speaker-original-figure')) { run.push(node); return; }\n"+anchor)
    theme=replace_once(theme,"!first.matches('.reblog-trail')) {","!first.matches('.reblog-trail,.speaker-inband-media,.speaker-original-figure')) {")
    anchor='  let pending = false;\n  function scheduleLayout() {'
    theme=replace_once(theme,anchor,SIZE+'\n'+anchor)
    theme=replace_once(theme,'      placeFigures();','      sizeOriginalReblogImages();\n      placeFigures();')
    head,tail=theme.split('</head>',1)
    return replace_once(head,'</style>','/* '+MARKER+' */\n'+(HERE/'media.css').read_text()+'\n</style>')+'</head>'+tail

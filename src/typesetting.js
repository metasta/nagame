
(() => {
  'use strict';

  // Read owner identity outside Posts, where Name cannot be a Link post title.
  const speakerOwner = document.querySelector('template.speaker-owner-source');
  function prepareSpeakerIdentity(scope) {
    scope.querySelectorAll('.speaker-owner-person:not(.speaker-unattributed)').forEach(person => {
      const name = person.querySelector('.speaker-owner-name');
      const portrait = person.querySelector('.speaker-owner-avatar');
      if (name) name.textContent = speakerOwner?.dataset.name || '';
      if (portrait) portrait.dataset.avatar = speakerOwner?.dataset.avatar || '';
    });
    // CSS backgrounds never enter the theme's media or caption classification.
    scope.querySelectorAll('.speaker-avatar[data-avatar]').forEach(portrait => {
      const value = portrait.dataset.avatar.trim();
      if (!value) return;
      try {
        const url = new URL(value, document.baseURI);
        if (!['https:', 'http:', 'file:', 'data:'].includes(url.protocol)) return;
        portrait.style.setProperty('--speaker-avatar-image', 'url(' + JSON.stringify(url.href) + ')');
      } catch (error) { /* The neutral portrait remains when the source is absent. */ }
    });
  }
  prepareSpeakerIdentity(document);

  // Keep date labels independent of the source file's character encoding.
  const digits = '\u3007\u4e00\u4e8c\u4e09\u56db\u4e94\u516d\u4e03\u516b\u4e5d';
  const kanjiNumber = number => (number >= 20 ? digits[Math.floor(number / 10)] : '') +
    (number >= 10 ? '\u5341' : '') + (number % 10 ? digits[number % 10] : '');
  document.querySelectorAll('time[datetime]').forEach(time => {
    // Braced regex quantifiers are interpreted as theme variables by Tumblr.
    const match = /^([0-9][0-9][0-9][0-9])-([0-9][0-9])-([0-9][0-9])$/.exec(time.dateTime);
    if (!match) return;
    time.textContent = [...match[1]].map(n => digits[Number(n)]).join('') + '\u5e74' +
      kanjiNumber(Number(match[2])) + '\u6708' + kanjiNumber(Number(match[3])) + '\u65e5';
  });
  // Capture the blog name outside Posts: inside Link posts, Name is the link title.
  document.querySelectorAll('.action-reply').forEach(link => {
    const nativeLike = link.closest('.post').querySelector('.like_button');
    const name = nativeLike?.dataset.blogName || document.body.dataset.blogName;
    if (name) link.href = 'https://www.tumblr.com/' + encodeURIComponent(name) + '/' + link.dataset.postId;
  });
  document.querySelectorAll('.action-count').forEach(label => {
    const count = Math.max(0, Math.floor(Number(label.dataset.count.replace(/,/g, '')) || 0));
    const units = [[1e15, 'Q'], [1e12, 'T'], [1e9, 'B'], [1e6, 'M'], [1e3, 'K']];
    const unit = units.find(pair => count >= pair[0]);
    label.textContent = unit ? String(Math.floor(count / unit[0])) + unit[1] : String(count);
    label.classList.toggle('is-wide', label.textContent.length > 3);
    label.hidden = count === 0;
    const link = label.closest('a');
    if (link.classList.contains('count-link')) link.hidden = count === 0;
    const exact = label.dataset.label + ': ' + count.toLocaleString('ja-JP') + '\u4ef6';
    link.title = exact;
    link.setAttribute('aria-label', exact + (link.classList.contains('action-reply') ? ' \u2014 Tumblr\u3067\u30b3\u30e1\u30f3\u30c8\u3059\u308b' : ' \u2014 \u30ea\u30a2\u30af\u30b7\u30e7\u30f3\u4e00\u89a7'));
  });
  // The native controls handle authentication and likes; these labels name their targets.
  document.querySelectorAll('.post-actions .reblog_button').forEach(button => button.setAttribute('aria-label', '\u30ea\u30d6\u30ed\u30b0\u3059\u308b'));
  document.querySelectorAll('.post-actions .like_button iframe').forEach(frame => frame.title = '\u3044\u3044\u306d');
  function chatIsQuoted(value) {
    const open = value[0];
    const close = open === '\u300c' ? '\u300d' : open === '\u300e' ? '\u300f' : '';
    if (!close || !value.endsWith(close)) return false;
    let depth = 0;
    for (let i = 0; i < value.length; i += 1) {
      if (value[i] === open) depth += 1;
      if (value[i] === close) depth -= 1;
      if (depth === 0) return i === value.length - 1;
    }
    return false;
  }
  document.querySelectorAll('.chat-turn').forEach(turn => {
    const speaker = turn.querySelector('.chat-speaker');
    if (speaker) {
      // Label contains Tumblr's delimiter; keep punctuation inside the name.
      const name = speaker.textContent.replace(/[:\uff1a]\s*$/, '').trim();
      if (name) speaker.textContent = name;
      else speaker.remove();
    }
    turn.classList.toggle('has-speaker', !!turn.querySelector('.chat-speaker'));
    const line = turn.querySelector('.chat-line');
    if (!line) return;
    const nodes = [];
    const walker = document.createTreeWalker(line, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
      acceptNode(node) {
        const element = node.nodeType === Node.ELEMENT_NODE ? node : node.parentElement;
        if (element.closest('rt, rp, script, style, template, noscript')) return NodeFilter.FILTER_REJECT;
        const svg = element.closest('svg');
        if (svg && svg !== node) return NodeFilter.FILTER_REJECT;
        if (node.nodeType === Node.TEXT_NODE || node.matches('br, img, svg')) return NodeFilter.FILTER_ACCEPT;
        return NodeFilter.FILTER_SKIP;
      }
    });
    while (walker.nextNode()) nodes.push(walker.currentNode);
    function trimEdge(reverse) {
      for (const node of reverse ? [...nodes].reverse() : nodes) {
        if (node.nodeType === Node.TEXT_NODE) {
          node.data = reverse ? node.data.replace(/\s+$/, '') : node.data.replace(/^\s+/, '');
          if (node.data) break;
        } else if (node.matches('br')) node.remove();
        else break;
      }
    }
    // Trailing line breaks become a visible space before the generated closing quote.
    // Trim the edges only; ruby, links, internal spaces and explicit internal breaks stay intact.
    trimEdge(false);
    trimEdge(true);
    const content = nodes.filter(node => line.contains(node)).map(node =>
      node.nodeType === Node.TEXT_NODE ? node.data : node.matches('br') ? String.fromCharCode(10) : '\ufffc'
    ).join('');
    line.classList.toggle('is-empty', content.length === 0);
    line.classList.toggle('is-quoted', chatIsQuoted(content));
  });
  // Apply the atomic-box treatment only to short numeric manual units.
  // Long upright phrases keep their ordinary inline wrapping behavior.
  document.querySelectorAll('.tcy,.upright').forEach(box => {
    if (/^(?:[0-9]|[0-9][0-9])$/.test(box.textContent)) box.classList.add('nagame-numeric-box');
  });
  // Evaluate a whole tag run: digits inside Latin words, dates or units stay together.
  function tagBoundary(character) {
    const point = character.codePointAt(0);
    return (point >= 0x2e80 && point <= 0x30ff) ||
      (point >= 0x31f0 && point <= 0x31ff) ||
      (point >= 0x3400 && point <= 0x9fff) ||
      (point >= 0xf900 && point <= 0xfaff) ||
      (point >= 0xff00 && point <= 0xffef) ||
      (point >= 0x20000 && point <= 0x3347f);
  }
  document.querySelectorAll('.tags a').forEach(tag => {
    const label = tag.textContent;
    const marker = label.startsWith('#') ? '#' : '';
    const fragment = document.createDocumentFragment();
    if (marker) fragment.append(document.createTextNode(marker));
    let run = '';
    function flush() {
      const value = run.trim();
      if (/^[0-9]+$/.test(value) && value.length <= 2) {
        const position = run.indexOf(value);
        fragment.append(document.createTextNode(run.slice(0, position)));
        const number = document.createElement('span');
        number.className = value.length === 1 ? 'tag-digits' : 'tag-tcy';
        number.textContent = value;
        fragment.append(number, document.createTextNode(run.slice(position + value.length)));
      } else fragment.append(document.createTextNode(run));
      run = '';
    }
    for (const character of label.slice(marker.length)) {
      if (tagBoundary(character)) {
        flush();
        fragment.append(document.createTextNode(character));
      } else run += character;
    }
    flush();
    tag.replaceChildren(fragment);
  });
  // Page 1 is newest: keep older pages on the left in visual and keyboard order.
  document.querySelectorAll('.pagination-pages').forEach(list => {
    const pages = [...list.children].sort((a, b) => Number(b.dataset.page) - Number(a.dataset.page));
    list.append(...pages);
  });
  document.querySelectorAll('.legacy-audio').forEach(audio => {
    const fallback = audio.querySelector('.audio-player-fallback');
    if (fallback && [...audio.children].some(child => child !== fallback)) fallback.remove();
  });
  function imageRatio(image) {
    const source = image.closest('[data-big-photo-width][data-big-photo-height]');
    const width = Number(source?.dataset.bigPhotoWidth) || Number(image.getAttribute('width')) || image.naturalWidth;
    const height = Number(source?.dataset.bigPhotoHeight) || Number(image.getAttribute('height')) || image.naturalHeight;
    return width > 0 && height > 0 ? width / height : 1;
  }
  // Reserve a visible box before lazy images load, including portrait photos.
  document.querySelectorAll('.post-media:not(.post-photoset) .legacy-media img').forEach(image => {
    function updateRatio() {
      const ratio = imageRatio(image);
      image.style.setProperty('--image-ratio', String(ratio));
    }
    updateRatio();
    image.addEventListener('load', updateRatio, { once: true });
  });
  // Recreate the row counts chosen by the author, preserving image order.
  document.querySelectorAll('.photoset-grid').forEach(gallery => {
    const photos = [...gallery.children];
    const layout = gallery.dataset.layout.trim();
    let rows = /^[1-3]+$/.test(layout) ? [...layout].map(Number) : [];
    if (rows.reduce((sum, count) => sum + count, 0) !== photos.length) {
      rows = photos.map(() => 1);
    }
    function updateRatios() {
      gallery.querySelectorAll('.photoset-row').forEach(row => {
        const rowPhotos = [...row.children];
        const ratios = rowPhotos.map(photo => {
          const image = photo.querySelector('img');
          const ratio = imageRatio(image);
          image.style.aspectRatio = String(ratio);
          return ratio;
        });
        // Flex grow sums below one leave unused space at the end of the row.
        const total = ratios.reduce((sum, ratio) => sum + ratio, 0);
        rowPhotos.forEach((photo, index) => {
          photo.style.setProperty('--photo-weight', String(100 * ratios[index] / total));
        });
      });
    }
    let offset = 0;
    gallery.replaceChildren();
    rows.forEach(count => {
      const row = document.createElement('div');
      row.className = 'photoset-row';
      photos.slice(offset, offset + count).forEach(photo => row.append(photo));
      gallery.append(row);
      offset += count;
    });
    updateRatios();
    photos.forEach(photo => photo.querySelector('img').addEventListener('load', updateRatios, { once: true }));
  });
  function reblogHasContent(body) {
    if (!body) return false;
    const copy = body.cloneNode(true);
    copy.querySelectorAll('script,style,link,meta,template,noscript').forEach(node => node.remove());
    return !!(copy.textContent.trim() || copy.querySelector('img,picture,figure,audio,video,iframe,embed,object,table,pre,hr'));
  }

  // Native answer trails contain commentary; Answer above remains independent.
  // Move the original Replies only when no native commentary body is available.
  document.querySelectorAll('.answer-native-trail').forEach(trail => {
    const native = [...trail.querySelectorAll(':scope > .reblog-entry > .reblog-body')];
    if (native.some(reblogHasContent)) return;
    const source = trail.nextElementSibling;
    if (!source?.matches('template.answer-native-fallback-source') || source.dataset.activated === 'true') return;
    trail.before(source.content);
    source.dataset.activated = 'true';
    trail.remove();
    prepareSpeakerIdentity(source.parentElement);
  });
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
  // Reuse the existing gallery frame and measured placement for single images.
  // Move original nodes, retaining image links, ALT controls and loaded state.
  const answerImageScope = '.answer-original, .answer-replies, .reblog-body, .reblog-fallback';
  document.querySelectorAll(answerImageScope).forEach(answer => {
    const candidates = [...answer.querySelectorAll('figure.tmblr-full, p')];
    candidates.forEach(node => {
      if (!node.isConnected || node.closest('.npf_row, .npf-gallery, .legacy-media')) return;
      if (node.querySelectorAll('img').length !== 1 ||
          node.querySelector('audio, video, iframe, embed, object, button, input, select, textarea')) return;
      if (node.matches('p')) {
        if (node.closest('figure') || node.textContent.trim()) return;
        const child = node.firstElementChild;
        if (node.children.length !== 1 || !(child.matches('img') ||
            child.matches('a') && child.children.length === 1 && child.firstElementChild.matches('img'))) return;
      }
      if (inlineImage(node.querySelector('img'))) return;
      let figure = node;
      const row = document.createElement('div');
      row.className = 'npf_row';
      const column = document.createElement('div');
      column.className = 'npf_col';
      node.before(row);
      row.append(column);
      if (!node.matches('figure')) {
        figure = document.createElement('figure');
        figure.className = 'tmblr-full';
        figure.append(node);
      }
      figure.classList.add('answer-single-image');
      column.append(figure);
    });
  });
  // Keep adjacent image rows together, without crossing an intervening paragraph.
  document.querySelectorAll('.npf_row').forEach(row => {
    const columns = [...row.children];
    if (!columns.length || !columns.every(column => column.matches('.npf_col') &&
        column.children.length === 1 && column.firstElementChild.matches('figure') &&
        column.querySelectorAll('img').length === 1 && !column.querySelector('video, audio, iframe'))) return;
    row.classList.add('npf-image-row');
    function updateRatios() {
      const ratios = columns.map(column => imageRatio(column.querySelector('img')));
      const total = ratios.reduce((sum, ratio) => sum + ratio, 0);
      columns.forEach((column, index) => {
        column.style.setProperty('--photo-weight', String(100 * ratios[index] / total));
        column.querySelector('img').style.aspectRatio = String(ratios[index]);
      });
    }
    updateRatios();
    columns.forEach(column => column.querySelector('img').addEventListener('load', updateRatios, { once: true }));
  });
  document.querySelectorAll('.npf-image-row').forEach(row => {
    if (row.parentElement.matches('.npf-gallery')) return;
    const gallery = document.createElement('div');
    gallery.className = 'npf-gallery';
    row.before(gallery);
    let next = row;
    while (next && (next.nodeType === Node.TEXT_NODE && !next.textContent.trim() ||
        next.nodeType === Node.ELEMENT_NODE && next.matches('.npf-image-row'))) {
      const following = next.nextSibling;
      gallery.append(next);
      next = following;
    }
  });
  // A caption must not change the ALT control's image-relative position.
  document.querySelectorAll('.post figure:has(> figcaption)').forEach(figure => {
    if (figure.querySelectorAll('img').length !== 1 ||
        figure.querySelector('audio, video, iframe, embed, object')) return;
    const image = figure.querySelector('img');
    const surface = [...figure.children].find(child => child === image ||
      child.matches('a, picture') && child.contains(image));
    if (surface && [...figure.children].every(child => child === surface ||
        child.matches('figcaption, .tmblr-alt-text-helper'))) {
      figure.classList.add('captioned-image');
    }
  });
  // Uploaded audio and provider embeds share a frame, without replacing controls.
  document.querySelectorAll('.post figure').forEach(figure => {
    let isAudio = !!figure.querySelector(':scope > audio');
    try {
      const npf = JSON.parse(figure.getAttribute('data-npf') || 'null');
      isAudio = isAudio || !!(npf && npf.type === 'audio');
    } catch (error) { /* An invalid provider descriptor must not stop layout. */ }
    if (isAudio) figure.classList.add('npf-audio');
  });
  document.querySelectorAll('.poll-post').forEach(poll => {
    // Tumblr's result link already points to its voting/results interface.
    // Reuse that node instead of adding a second link to the same screen.
    let link = poll.querySelector('a.poll-see-results, a.poll-open');
    const destination = link || poll.querySelector('a.poll-row');
    if (!destination) return;
    if (!link) {
      link = document.createElement('a');
      link.href = destination.href;
      link.target = destination.target;
      poll.append(link);
    }
    link.classList.add('poll-open');
    link.relList.add('noopener');
    link.textContent = "Tumblr\u3067\u6295\u7968\u30fb\u7d50\u679c\u3092\u898b\u308b";
  });
  document.querySelectorAll('.poll-post').forEach(poll => {
    poll.classList.add('poll-figure');
    const panel = document.createElement('div');
    panel.className = 'poll-figure-panel';
    panel.append(...poll.childNodes);
    poll.append(panel);
    const unit = poll.closest('.poll-unit');
    const description = unit?.querySelector(':scope > .poll-description');
    if (description && (description.textContent.trim() || description.querySelector('img, audio, video, iframe'))) {
      unit.classList.add('poll-figure-unit');
      description.classList.add('post-caption');
      poll.dataset.hasCaption = 'true';
    }
  });
  // Keep the full thumbnail visible instead of putting its title over the image.
  document.querySelectorAll('.npf-link-block .poster > .title').forEach(title => {
    title.parentElement.after(title);
  });
  // Preserve the player's original proportions before making its width responsive.
  document.querySelectorAll('.legacy-video iframe, .tumblr_video_container iframe').forEach(frame => {
    const dimension = (element, name) => {
      const absolute = value => /^\d+(?:\.\d+)?(?:px)?$/.test(value || '') ? Number.parseFloat(value) : 0;
      return absolute(element.style[name]) || absolute(element.getAttribute(name));
    };
    for (const source of [frame, frame.closest('.tumblr_video_container')]) {
      if (!source) continue;
      const width = dimension(source, 'width');
      const height = dimension(source, 'height');
      if (width > 0 && height > 0) {
        frame.style.setProperty('--video-ratio', width + ' / ' + height);
        break;
      }
    }
  });
  document.querySelectorAll('.post a.read_more').forEach(link => {
    link.textContent = "\u3055\u3089\u306b\u8868\u793a";
  });
  function npfReadMoreOnly(nodes) {
    const visible = nodes.filter(node => node.nodeType === Node.ELEMENT_NODE ? !node.matches('.answer-person[hidden]') : node.textContent.trim());
    if (visible.length !== 1 || visible[0].nodeType !== Node.ELEMENT_NODE) return false;
    const element = visible[0];
    if (element.matches('a.read_more')) return true;
    return element.matches('p') && element.children.length === 1 &&
      element.firstElementChild.matches('a.read_more') &&
      element.textContent.trim() === element.firstElementChild.textContent.trim();
  }
  if (!CSS.supports('writing-mode', 'vertical-rl') || !CSS.supports('column-width', '20rem')) return;
  // Keep Tumblr-generated NPF markup intact; wrap runs of text and media only.
  const mediaSelector = '.reblog-credited-media, figure, picture, video, audio, iframe, embed, object, pre, table, .npf-gallery, .npf_row, .npf-link-block, .poll-post, .tmblr-embed, .legacy-media, .link-card';
  const mixedContainerSelector = 'blockquote, div, section, article, aside';
  const flows = [];
  const figureGroups = [];
  function inlineImage(image) {
    const width = Number(image.getAttribute('width'));
    const height = Number(image.getAttribute('height'));
    const inline = image.matches('.emoji, .emojione, .twemoji, [data-emoji], .nagame-inline-image') ||
      (width > 0 && width <= 48 && height > 0 && height <= 48);
    if (inline) image.classList.add('nagame-inline-image');
    return inline;
  }
  function hasMedia(element) {
    return [...element.querySelectorAll(mediaSelector + ', img')].some(child =>
      !child.closest('.post-actions') && (!child.matches('img') || !inlineImage(child)));
  }
  // Adopted native NPF list hierarchy.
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
  // nagame:aozora-ruby:start
  // Explicit Aozora notation only. Complete units stay within one text node.
  const aozoraRuby = (() => {
    const SKIP = 'ruby,rt,rp,pre,code,kbd,samp,script,style,textarea,button,input,select,option,svg,math,template,noscript,[contenteditable],.post-actions,.post-meta,.post-date,.reblog-author,.answer-person,.tmblr-alt-text-helper';
    const FORBIDDEN = /[\uFF5C\u300A\u300B\u2028\u2029]/u;
    const invalidPart = value => FORBIDDEN.test(value) ||
      value.includes(String.fromCharCode(13)) || value.includes(String.fromCharCode(10));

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
        if (!base.trim() || invalidPart(base)) return null;
        const close = text.indexOf('\u300B', open + 1);
        if (close < 0) return null;
        const reading = text.slice(open + 1, close);
        if (!reading.trim() || invalidPart(reading) || text[close + 1] === '\u300B') return null;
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
    return Object.freeze({ parseNotation, convert });
  })();
  // nagame:aozora-ruby:end
  // NPF source comparisons must finish before notation changes visible text.
  // Run before caption classification: captionInfo already excludes RT/RP.
  document.querySelectorAll('.post-content, .post-caption, .site-description, .content-source').forEach(scope => aozoraRuby.convert(scope));
  const preparedReblogContainers = new WeakSet();
  function prepare(container) {
    if (preparedReblogContainers.has(container)) return;
    preparedReblogContainers.add(container);
    let run = [];
    const parts = [];
    function flush() {
      if (!run.length) return;
      if (!run.some(node => node.nodeType === Node.ELEMENT_NODE ? !node.matches('.answer-person[hidden], .reblog-entry[hidden]') : node.textContent.trim())) {
        run = [];
        return;
      }
      const flow = document.createElement('div');
      flow.className = 'text-flow';
      if (container.closest('.post-content, .post-caption') && npfReadMoreOnly(run)) flow.classList.add('read-more-flow');
      if (container.closest('.post-content') && run.every(node =>
          node.nodeType === Node.ELEMENT_NODE ? /^H[1-6]$/.test(node.tagName) : !node.textContent.trim())) {
        flow.classList.add('heading-flow');
      }
      const text = document.createElement('div');
      text.className = 'typeset';
      container.insertBefore(flow, run[0]);
      flow.append(text);
      run.forEach(node => text.append(node));
      const part = { kind: 'text', flow, text, nodes: run.slice(), active: true };
      flows.push(part);
      parts.push(part);
      run = [];
    }
    [...container.childNodes].forEach(node => {
      if (node.nodeType === Node.COMMENT_NODE) return;
      const element = node.nodeType === Node.ELEMENT_NODE;
      if (element && node.matches('.answer-replies[hidden]')) return;
      // Tumblr's Customizer inserts progress scripts between post blocks.
      if (element && node.matches('script, style, link, meta, template, noscript')) return;
      if (element && node.matches('.poll-description.post-caption')) {
        flush();
        parts.push({ kind: 'barrier', node });
        return;
      }
      if (element && node.matches('.speaker-inband-media,.speaker-original-figure')) { run.push(node); return; }
      const trail = element && node.matches('.reblog-trail:not(.reblog-inline-trail)');
      const media = element && (node.matches(mediaSelector) || (node.matches('img') && !inlineImage(node)));
      const nestedMedia = element && !media && hasMedia(node);
      // A lone heading belongs with this single audio item, before flow capture.
      if (element && node.matches('figure.npf-audio')) {
        const meaningful = run.filter(item =>
          item.nodeType === Node.ELEMENT_NODE || item.textContent.trim());
        const singleAudio = container.querySelectorAll('figure.npf-audio').length === 1;
        if (singleAudio && meaningful.length === 1 &&
            meaningful[0].nodeType === Node.ELEMENT_NODE &&
            /^H[1-6]$/.test(meaningful[0].tagName) && !meaningful[0].matches('.post-title')) {
          const heading = meaningful[0];
          let caption = node.querySelector(':scope > figcaption');
          if (!caption) {
            caption = document.createElement('figcaption');
            caption.className = 'audio-caption';
            node.prepend(caption);
          }
          const title = caption.querySelector('.audio-details > .title');
          const normalise = value => value.trim().replace(/\s+/g, ' ');
          if (title && !title.querySelector('a, button, input, select, textarea') &&
              normalise(heading.textContent) === normalise(title.textContent)) {
            title.hidden = true;
          }
          heading.classList.add('audio-heading');
          caption.prepend(heading);
          run = run.filter(item => item !== heading);
        }
      }
      if (trail || media || nestedMedia) {
        flush();
        if (trail) {
          parts.push({ kind: 'barrier', node });
          if (node.matches('.reblog-stream')) prepare(node);
          else node.querySelectorAll('.reblog-body, .reblog-reading-stream').forEach(body => {
            if (body.closest('.reblog-trail') === node && !body.closest('.reblog-entry[hidden]')) prepare(body);
          });
        }
        else if (nestedMedia && node.matches(mixedContainerSelector)) {
          parts.push({ kind: 'barrier', node });
          node.classList.add('mixed-flow');
          prepare(node);
        }
        else {
          const block = document.createElement('div');
          block.className = 'media-block';
          container.insertBefore(block, node);
          block.append(node);
          if (node.matches('.npf-gallery') && container.closest('.post-content')) {
            const rows = [...node.children].filter(row => row.matches('.npf_row'));
            const inset = document.createElement('div');
            inset.className = 'npf-inband';
            const cursor = document.createElement('span');
            cursor.className = 'npf-cursor';
            cursor.setAttribute('aria-hidden', 'true');
            parts.push({ kind: 'gallery', gallery: node, block, rows, inset, cursor,
              widths: rows.map(row => [row.style.getPropertyValue('width'), row.style.getPropertyPriority('width')]) });
          } else if (node.matches('.poll-post.poll-figure') &&
                     node.dataset.hasCaption !== 'true' && container.closest('.post-content')) {
            const inset = document.createElement('div');
            inset.className = 'npf-inband poll-inband';
            const cursor = document.createElement('span');
            cursor.className = 'npf-cursor';
            cursor.setAttribute('aria-hidden', 'true');
            parts.push({ kind: 'poll', poll: node, block, inset, cursor });
          } else parts.push({ kind: 'barrier', node, block });
        }
      } else run.push(node);
    });
    flush();
    parts.forEach((part, index) => {
      if (part.kind !== 'poll') return;
      const body = candidate => candidate?.kind === 'text' &&
        !candidate.flow.classList.contains('read-more-flow') &&
        candidate.nodes.some(node => node.textContent.trim());
      part.noBodyNeighbours = !body(parts[index - 1]) && !body(parts[index + 1]);
    });
    if (parts.some(part => part.kind === 'gallery' || part.kind === 'poll')) figureGroups.push({ container, parts });
  }
  function captionInfo(caption) {
    const copy = caption.cloneNode(true);
    copy.querySelectorAll('rt, rp, script, style, template, noscript').forEach(node => node.remove());
    const count = [...copy.textContent.replace(/\s+/g, '')].length;
    const paragraphs = [...copy.querySelectorAll('p')].filter(p => p.textContent.trim()).length;
    const structured = !!copy.querySelector('blockquote, ul, ol, h1, h2, h3, h4, h5, h6, pre, table, figure, picture, img, video, audio, iframe');
    return count > 120 || (paragraphs >= 3 && count >= 60) || structured;
  }
  // A reblog without commentary must not display an empty commentary label.
  document.querySelectorAll('.answer-replies').forEach(replies => {
    const body = replies.cloneNode(true);
    body.querySelector('.answer-person')?.remove();
    if (!body.textContent.trim() && !body.querySelector('img, picture, figure, audio, video, iframe, embed, object, table, pre, hr')) {
      replies.hidden = true;
    }
  });
  // The wrappers identify original content before preparation. Flatten our own
  // wrappers so a short question and following prose share the same text run.
  document.querySelectorAll('.answer-original, .answer-replies').forEach(block => {
    if (block.hidden) return;
    const person = block.querySelector(':scope > .answer-person');
    person?.classList.add('answer-section-start');
    if (person && block.matches('.answer-replies') && block.querySelector(':scope > .reblog-trail .reblog-author')) {
      person.hidden = true;
    }
    block.replaceWith(...block.childNodes);
  });
  document.querySelectorAll('.reblog-entry > .reblog-author').forEach(author => {
    const name = author.querySelector('.reblog-name');
    const link = author.querySelector('.reblog-author-link');
    if (name && link) link.append(name);
  });
  // Native trail metadata supplies provenance; do not parse ordinary quotations.
  document.querySelectorAll('.reblog-entry > .reblog-author .reblog-role').forEach(role => {
    const entry = role.closest('.reblog-entry');
    const answer = role.closest('.answer-native-trail');
    const original = entry.classList.contains('is-original');
    const symbol = entry.querySelector(':scope > .reblog-author > .speaker-symbol-reblog');
    symbol?.classList.toggle('is-original', original && !answer);
    role.textContent = answer ? '\u56de\u7b54\u3078\u306e\u8ffd\u8a18' : original ? '\u539f\u6295\u7a3f' : '\u8ffd\u8a18';
  });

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
        !first.matches('.reblog-trail,.speaker-inband-media,.speaker-original-figure')) {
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


  // Continue original Answer and native commentary in the same outer text run.
  // Media-first contributions already retain their credited-media wrapper.
  document.querySelectorAll('.answer-native-trail.reblog-stream').forEach(trail => {
    if (!trail.hidden) trail.replaceWith(...trail.childNodes);
  });
  // Text-only nested trails retain their wrapper and indentation, but belong
  // to the same native columns rather than a new full-width text flow.
  document.querySelectorAll('.reblog-stream .reblog-trail.reblog-stream').forEach(trail => {
    if (!hasMedia(trail) && !trail.querySelector('.text-flow, .typeset, .reblog-entry:not([hidden])')) {
      trail.classList.add('reblog-inline-trail');
    }
  });
  const shortCaptions = [];
  document.querySelectorAll('.post-caption').forEach(caption => {
    if (caption.matches('.reblog-caption')) {
      const entries = [...caption.querySelectorAll(':scope > .reblog-trail > .reblog-entry')].filter(entry => !entry.hidden);
      const fallback = caption.querySelector(':scope > .reblog-fallback');
      const streams = [...caption.querySelectorAll(':scope > .reblog-trail > .reblog-reading-stream')];
      if (entries.length || streams.length) {
        if (fallback) fallback.hidden = true;
        streams.forEach(prepare);
        entries.forEach(entry => {
          const body = entry.querySelector(':scope > .reblog-body');
          if (captionInfo(body)) { entry.classList.add('reblog-long'); prepare(body); }
          else { entry.classList.add('reblog-short'); shortCaptions.push(body); }
        });
      } else if (fallback) {
        if (captionInfo(fallback)) { caption.classList.add('reblog-legacy-body'); prepare(fallback); }
        else shortCaptions.push(fallback);
      }
    } else if (captionInfo(caption)) caption.classList.add('is-body');
    else shortCaptions.push(caption);
  });
  document.querySelectorAll('.post-content, .post-caption.is-body, .site-description, .content-source').forEach(prepare);
  document.querySelectorAll('.post').forEach(post => {
    const content = post.querySelector('.post-content');
    if (content.children.length === 1 && content.firstElementChild.matches('.media-block') &&
        content.firstElementChild.querySelector('img, video, audio, iframe') &&
        !content.firstElementChild.querySelector('.npf-gallery, .npf-audio, figure > audio')) post.classList.add('post-media');
  });
  // Embedded media does not make every surrounding caption paragraph long.
  // Keep the adopted short-caption typography for each plain prose run.
  flows.forEach(({ flow, text }) => {
    if (!flow.closest('.reblog-caption') || flow.classList.contains('read-more-flow') ||
        captionInfo(text) || text.querySelector('.npf_quote, .npf_chat, .npf_quirky')) return;
    flow.classList.add('reblog-short-caption-flow');
    shortCaptions.push(text);
  });
  // A shared policy for reading text and Japanese emphasis: protect complete
  // numeric/Latin/address tokens before selecting short independent digits.
  function verticalNumberRanges(value, clusters) {
    const japanese = /^[\p{Script_Extensions=Han}\p{Script_Extensions=Hiragana}\p{Script_Extensions=Katakana}]/u;
    const boundary = grapheme => japanese.test(grapheme) || /^[\uff08\uff09\uff3b\uff3d\uff5b\uff5d]/u.test(grapheme);
    const addresses = [...value.matchAll(/(?:https?:\/\/|www\.)[^\s<>\u300c\u300d\u300e\u300f\uff08\uff09\u3008\u3009\u300a\u300b\u3010\u3011\u3001\u3002\uff0c\uff0e]+|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]+/g)].map(match => ({ from: match.index, to: match.index + match[0].length }));
    const numbers = [];
    let start = -1;
    function flush(end) {
      if (start < 0) return;
      const from = clusters[start].index;
      const to = end < clusters.length ? clusters[end].index : value.length;
      const run = value.slice(from, to);
      let before = start - 1, after = end;
      while (before >= 0 && /^\s+$/.test(clusters[before].segment)) before--;
      while (after < clusters.length && /^\s+$/.test(clusters[after].segment)) after++;
      if (/^(?:[0-9]|[0-9][0-9])$/.test(run) && !addresses.some(range => from < range.to && to > range.from) &&
          (before < 0 || boundary(clusters[before].segment)) &&
          (after === clusters.length || boundary(clusters[after].segment))) numbers.push({ from, to, length: run.length });
      start = -1;
    }
    clusters.forEach((part, index) => {
      if (boundary(part.segment) || /^\s+$/.test(part.segment)) flush(index);
      else if (start < 0) start = index;
    });
    flush(clusters.length);
    return numbers;
  }
  // A single outer i/em is an emphasis unit. Japanese-containing units use
  // marks throughout; wholly European units keep the author's italic styling.
  function prepareJapaneseEmphasis(scope) {
    if (typeof Intl.Segmenter !== 'function' ||
        !CSS.supports('text-emphasis', 'filled sesame') ||
        !CSS.supports('text-emphasis-position', 'over right')) return;
    const segmenter = new Intl.Segmenter('ja', { granularity: 'grapheme' });
    const japanese = /^[\p{Script_Extensions=Han}\p{Script_Extensions=Hiragana}\p{Script_Extensions=Katakana}]/u;
    // Short Script=... property names are stripped by Tumblr as theme tags.
    const letterOrNumber = /^[\p{General_Category=Letter}\p{General_Category=Number}]/u;
    const excluded = 'rt, rp, code, kbd, samp, pre, script, style, template, noscript, svg, math, textarea, button, figure:not(.speaker-original-figure), figcaption:not(.speaker-original-long-caption), .media-block, .speaker-inband-media, .reblog-short-caption-flow, .speaker-original-short-caption, .nagame-japanese-emphasis';
    scope.querySelectorAll('.typeset').forEach(text => {
      const units = [...text.querySelectorAll('em, i')].filter(unit => {
        if (unit.closest(excluded)) return false;
        const outer = unit.parentElement.closest('em, i');
        return !outer || !text.contains(outer);
      });
      units.forEach(unit => {
        const entries = [];
        let value = '';
        const walker = document.createTreeWalker(unit, NodeFilter.SHOW_TEXT);
        while (walker.nextNode()) {
          const node = walker.currentNode;
          const parent = node.parentElement;
          // An annotation is not base text. Other excluded content is opaque:
          // a number must not join through a code or media block.
          if (parent.closest('rt, rp')) continue;
          if (parent.closest(excluded)) { value += '\ufffc'; continue; }
          entries.push({ node, offset: value.length });
          value += node.data;
        }
        const clusters = [...segmenter.segment(value)];
        if (!clusters.some(part => japanese.test(part.segment) && letterOrNumber.test(part.segment))) return;
        const numbers = verticalNumberRanges(value, clusters);
        entries.forEach(entry => {
          const node = entry.node;
          const manual = node.parentElement.closest('.tcy, .upright');
          if (manual && unit.contains(manual)) {
            manual.classList.add('nagame-japanese-emphasis');
            return;
          }
          const span = document.createElement('span');
          span.className = 'nagame-japanese-emphasis';
          let position = 0;
          if (CSS.supports('text-combine-upright', 'all')) {
            numbers.filter(number => number.from >= entry.offset &&
              number.to <= entry.offset + node.data.length).forEach(number => {
              const from = number.from - entry.offset;
              const to = number.to - entry.offset;
              span.append(document.createTextNode(node.data.slice(position, from)));
              const digits = document.createElement('span');
              digits.className = (number.length === 1 ? 'upright' : 'tcy') + ' nagame-auto-number';
              digits.textContent = node.data.slice(from, to);
              span.append(digits);
              position = to;
            });
          }
          span.append(document.createTextNode(node.data.slice(position)));
          node.replaceWith(span);
        });
      });
    });
  }
  prepareJapaneseEmphasis(document);

  // All six Body heading levels introduce the prose after them. The Title field
  // and headings moved into media UI retain their own layout.
  document.querySelectorAll('.post .typeset :is(h1,h2,h3,h4,h5,h6):not(.post-title)').forEach(heading => {
    if (!heading.closest('.media-block,.speaker-inband-media,figcaption:not(.speaker-original-long-caption)')) {
      heading.classList.add('npf-body-heading');
    }
  });
  document.querySelectorAll('.post .typeset').forEach(text => {
    let container = text;
    while (container) {
      const first = [...container.childNodes].find(node => node.nodeType === Node.ELEMENT_NODE ?
        !node.matches('[hidden],script,style,link,meta,template,noscript') :
        node.nodeType === Node.TEXT_NODE && node.textContent.trim());
      if (!first || first.nodeType !== Node.ELEMENT_NODE) break;
      if (first.matches('.npf-body-heading')) {
        first.classList.add('npf-leading-heading');
        break;
      }
      container = first.matches('div,section,article,aside') ? first : null;
    }
  });
  // Classify only an explicitly small whole paragraph; never infer a source
  // from its wording. Original elements, text, breaks and links stay intact.
  function prepareSmallNotes(scope) {
    scope.querySelectorAll('.post-content p, .post-caption p').forEach(paragraph => {
      if (paragraph.closest('.source, .nagame-small-note, pre, code, kbd, samp, script, style, template, noscript') ||
          !paragraph.querySelector('small') || !paragraph.textContent.trim() ||
          paragraph.querySelector('img, picture, audio, video, iframe, embed, object, svg, math, input, button, textarea, select')) return;
      const walker = document.createTreeWalker(paragraph, NodeFilter.SHOW_TEXT);
      while (walker.nextNode()) {
        if (!walker.currentNode.data.trim()) continue;
        const small = walker.currentNode.parentElement.closest('small');
        if (!small || !paragraph.contains(small)) return;
      }
      paragraph.classList.add('nagame-small-note');
    });
  }
  prepareSmallNotes(document);
  function prepareProseParagraphs(scope) {
    const excluded = 'blockquote,li,pre,table,code,kbd,samp,button,textarea,[contenteditable],.npf_quote,.npf_chat,.npf_quirky,.source,.content-source,.nagame-small-note,.read-more-flow,.reblog-author,.reblog-stream-author,.answer-person,.answer-question-text,.speaker-person,.speaker-original-short-caption,.reblog-short-caption-flow,.media-block,.speaker-inband-media,figure:not(.speaker-original-figure),figcaption:not(.speaker-original-long-caption),.nagame-preserve-paragraphs';
    scope.querySelectorAll('.post .typeset p').forEach(paragraph => {
      if (paragraph.closest(excluded) || paragraph.querySelector('br')) return;
      const walker = document.createTreeWalker(paragraph, NodeFilter.SHOW_TEXT);
      let text = '';
      while (walker.nextNode()) {
        if (!walker.currentNode.parentElement.closest('rt,rp,script,style,template')) text += walker.currentNode.data;
      }
      if (!text.trim()) return;
      const style = getComputedStyle(paragraph);
      if (paragraph.style.getPropertyValue('text-indent') || Number.parseFloat(style.textIndent) !== 0 ||
          ['center','end','right'].includes(style.textAlign) || style.writingMode === 'horizontal-tb') return;
      paragraph.classList.add('nagame-prose-paragraph');
      // Formatting whitespace is ignored; authored visible spaces stay intact.
      let start = 0;
      while (start < text.length && [9,10,13,32].includes(text.charCodeAt(start))) start++;
      if (![0x3000,0xa0].includes(text.charCodeAt(start))) {
        paragraph.classList.add('nagame-prose-indent');
      }
    });
  }
  prepareProseParagraphs(document);
  function prepareVerticalNumbers(scope) {
    if (typeof Intl.Segmenter !== 'function' ||
        !CSS.supports('text-combine-upright', 'all')) return;
    const segmenter = new Intl.Segmenter('ja', { granularity: 'grapheme' });
    const japanese = /^[\p{Script_Extensions=Han}\p{Script_Extensions=Hiragana}\p{Script_Extensions=Katakana}]/u;
    const letterOrNumber = /^[\p{General_Category=Letter}\p{General_Category=Number}]/u;
    const blocks = 'p,h1,h2,h3,h4,h5,h6,li,dt,dd,blockquote,div,section,article,aside,footer,figcaption,.chat-line';
    const excluded = 'rt,rp,code,kbd,samp,pre,script,style,template,noscript,svg,math,button,textarea,table,.tcy,.upright,.nagame-auto-number,.nagame-vertical-number,.read-more-flow,.reblog-author,.reblog-stream-author,.answer-person,.speaker-person,.chat-speaker,.reblog-short-caption-flow,.speaker-original-short-caption,.media-block,.speaker-inband-media,figure:not(.speaker-original-figure),figcaption:not(.speaker-original-long-caption),[lang]:not([lang|="ja"])';
    const roots = [...scope.querySelectorAll('.typeset,.site-title')].filter(text => !text.parentElement.closest('.typeset,.site-title'));
    roots.forEach(text => {
      [text, ...text.querySelectorAll(blocks)].forEach(unit => {
        // This pass only changes short ASCII digits; emphasis has its own pass.
        if (!/[0-9]/.test(unit.textContent) || unit.closest(excluded) ||
            !getComputedStyle(unit).writingMode.startsWith('vertical')) return;
        const entries = [];
        let value = '';
        const walker = document.createTreeWalker(unit, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
        while (walker.nextNode()) {
          const node = walker.currentNode;
          if (node.nodeType === Node.ELEMENT_NODE) {
            if (node.matches('br,hr')) value += '\ufffc';
            continue;
          }
          const parent = node.parentElement;
          if (parent.closest('rt,rp')) continue;
          if (parent.closest(excluded) || parent.closest(blocks) !== unit) {
            value += '\ufffc'; continue;
          }
          const style = getComputedStyle(parent);
          if (!style.writingMode.startsWith('vertical') || style.textOrientation !== 'mixed') {
            value += '\ufffc'; continue;
          }
          // Existing i/em has its own adopted numeric policy. Read its context,
          // but do not alter its numbers, italic styles or emphasis marks here.
          entries.push({ node, offset: value.length, mutable: !parent.closest('i,em') });
          value += node.data;
        }
        const clusters = [...segmenter.segment(value)];
        if (!clusters.some(part => japanese.test(part.segment) && letterOrNumber.test(part.segment))) return;
        const numbers = verticalNumberRanges(value, clusters);
        entries.forEach(entry => {
          if (!entry.mutable) return;
          const selected = numbers.filter(n => n.from >= entry.offset && n.to <= entry.offset + entry.node.data.length);
          if (!selected.length) return;
          const fragment = document.createDocumentFragment();
          let position = 0;
          selected.forEach(n => {
            const from = n.from - entry.offset, to = n.to - entry.offset;
            fragment.append(document.createTextNode(entry.node.data.slice(position, from)));
            const span = document.createElement('span');
            span.className = 'nagame-vertical-number ' + (n.length === 1 ? 'upright' : 'tcy');
            span.textContent = entry.node.data.slice(from, to);
            fragment.append(span);
            position = to;
          });
          fragment.append(document.createTextNode(entry.node.data.slice(position)));
          entry.node.replaceWith(fragment);
        });
      });
    });
  }
  prepareVerticalNumbers(document);
  let figureRevision = 0;
  let figureLayoutKey = '';
  function restoreFigureRows(part) {
    part.rows.forEach((row, index) => {
      const original = part.widths[index];
      if (original[0]) row.style.setProperty('width', original[0], original[1]);
      else row.style.removeProperty('width');
    });
  }
  function galleryDimensions(part, lineLength, width) {
    // Captions and other controls retain their independent layout and state.
    if (part.gallery.querySelector('figcaption, p, blockquote, ul, ol, button, input, select, textarea, audio, video, iframe')) return null;
    const rows = part.rows.map(row => {
      const images = [...row.querySelectorAll('img')];
      if (!images.length || images.some(image => {
        const origin = image.closest('[data-big-photo-width][data-big-photo-height]');
        const w = Number(origin?.dataset.bigPhotoWidth) || Number(image.getAttribute('width')) || image.naturalWidth;
        const h = Number(origin?.dataset.bigPhotoHeight) || Number(image.getAttribute('height')) || image.naturalHeight;
        return !(w > 0 && h > 0);
      })) return null;
      return { count: images.length, ratio: images.reduce((sum, image) => sum + imageRatio(image), 0) };
    });
    if (!rows.length || rows.some(row => !row)) return null;
    // Fixed 24px padding, 1px border and 8px gaps never scale with the images.
    const rowWidth = Math.min(500, width - 50);
    const gaps = rows.map(row => Math.max(0, row.count - 1) * 8);
    const imageWidths = gaps.map(gap => rowWidth - gap);
    const availableHeight = lineLength - 50 - Math.max(0, rows.length - 1) * 8;
    if (availableHeight <= 0 || imageWidths.some(value => value <= 0)) return null;
    const imageHeight = rows.reduce((sum, row, index) => sum + imageWidths[index] / row.ratio, 0);
    const scale = Math.min(1, availableHeight / imageHeight);
    return { gaps, widths: imageWidths.map(value => value * scale) };
  }
  function placeGallery(part, active) {
    if (!active || active.flow.classList.contains('heading-flow')) return false;
    const text = active.text;
    const textRect = text.getBoundingClientRect();
    const dimensions = galleryDimensions(part, textRect.height, text.clientWidth);
    if (!dimensions || textRect.height <= 0) return false;
    // Match the figure's margins, including collapse with preceding quotations.
    part.cursor.style.margin = '0 24px';
    text.append(part.cursor);
    const cursorRect = part.cursor.getBoundingClientRect();
    const remaining = Math.max(0, Math.min(text.clientWidth, cursorRect.left - textRect.left));
    const available = Math.max(0, remaining - 24 - 2);
    const scales = dimensions.widths.map((width, index) => (available - 50 - dimensions.gaps[index]) / width);
    const scale = Math.max(0, Math.min(1, ...scales));
    part.cursor.remove();
    // A reduction of 20 percent or more keeps the original independent frame.
    if (scale <= .8 + .000001 || available <= 50) return false;
    const rowWidths = dimensions.widths.map((width, index) => width * scale + dimensions.gaps[index]);
    part.inset.style.setProperty('--figure-width', Math.max(...rowWidths) + 50 + 'px');
    part.rows.forEach((row, index) => row.style.width = rowWidths[index] + 'px');
    part.inset.append(part.gallery);
    text.append(part.inset);
    const rects = [...part.inset.getClientRects()];
    const actual = part.inset.getBoundingClientRect();
    const fits = rects.length === 1 && Math.abs(actual.top - cursorRect.top) <= 1 &&
      actual.left >= textRect.left + 23 && actual.right <= cursorRect.left + 1 &&
      actual.height <= textRect.height + 1 &&
      part.gallery.scrollWidth <= part.gallery.clientWidth + 1 &&
      part.gallery.scrollHeight <= part.gallery.clientHeight + 1;
    if (fits) {
      part.block.hidden = true;
      return true;
    }
    part.block.append(part.gallery);
    part.inset.remove();
    restoreFigureRows(part);
    return false;
  }
  function placePoll(part, active) {
    const poll = part.poll;
    poll.dataset.placement = 'independent';
    poll.dataset.reason = 'no-previous-text';
    delete poll.dataset.widthReduction;
    delete poll.dataset.naturalHeight;
    if (part.noBodyNeighbours) {
      poll.dataset.reason = 'no-body-neighbours';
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
    function sideCandidate(part, bands, natural) {
      if (bands < 2 || part.flow.matches('.heading-flow, .read-more-flow')) return null;
      const text = part.text;
      const line = text.getBoundingClientRect().height;
      const style = getComputedStyle(text);
      const gap = parseFloat(style.columnGap) || 0;
      const extent = bands * line + (bands - 1) * gap;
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
        const side = isBody(part) ? sideCandidate(part, requested, natural) : null;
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
  function placeFigures() {
    if (!figureGroups.length) return;
    // Observer notifications caused by our own moves do not repeat composition.
    const key = [innerWidth, innerHeight, devicePixelRatio, figureRevision,
      ...figureGroups.map(group => {
        const style = getComputedStyle(group.container);
        return [group.container.clientWidth, style.font, style.getPropertyValue('--line-length')].join('/');
      })].join('|');
    if (key === figureLayoutKey) return;
    figureLayoutKey = key;
    const focusBefore = document.activeElement;
    const keepStreamFocus = focusBefore?.closest('.reblog-stream') || focusBefore?.closest('.post-content')?.querySelector('.poll-post');
    for (const group of figureGroups) {
      if (group.parts.some(part => part.kind === 'poll') &&
          !group.parts.some(part => part.kind === 'gallery' && !part.gallery.querySelector('figcaption'))) {
        placePollRows(group);
        continue;
      }
      // Keep every original node and wrapper. Restore the initial boundaries first.
      group.parts.forEach(part => {
        if (part.kind === 'text') {
          part.nodes.forEach(node => part.text.append(node));
          part.flow.hidden = false;
          part.flow.classList.remove('ends-reading');
          part.active = true;
        } else if (part.kind === 'gallery') {
          part.block.append(part.gallery);
          part.block.hidden = false;
          part.inset.remove();
          restoreFigureRows(part);
        } else if (part.kind === 'poll') {
          part.block.append(part.poll);
          part.block.hidden = false;
          part.inset.remove();
        }
      });
      let active = null;
      let continueText = false;
      for (const part of group.parts) {
        if (part.kind === 'text') {
          if (active && continueText) {
            part.nodes.forEach(node => active.text.append(node));
            part.flow.hidden = true;
            part.active = false;
          } else active = part;
          continueText = false;
        } else if (part.kind === 'gallery') {
          continueText = placeGallery(part, active);
          if (!continueText) active = null;
        } else if (part.kind === 'poll') {
          continueText = placePoll(part, active);
          if (!continueText) active = null;
        } else {
          active = null;
          continueText = false;
        }
      }
      if (group.container.matches('.post-content, .mixed-flow')) {
        const visible = [...group.container.children].filter(node => !node.hidden);
        const last = visible[visible.length - 1];
        if (last && last.matches('.text-flow')) last.classList.add('ends-reading');
      }
    }
    if (keepStreamFocus && focusBefore.isConnected && document.activeElement !== focusBefore) {
      focusBefore.focus({ preventScroll: true });
    }
  }
  function singleLine(caption) {
    const walker = document.createTreeWalker(caption, NodeFilter.SHOW_TEXT);
    const tops = [];
    let node;
    while ((node = walker.nextNode())) {
      if (!node.textContent.trim() || node.parentElement.closest('rt, rp, script, style, template, noscript')) continue;
      const range = document.createRange();
      range.selectNodeContents(node);
      [...range.getClientRects()].filter(rect => rect.width > 0 && rect.height > 0).forEach(rect => {
        if (!tops.some(top => Math.abs(top - rect.top) < 2)) tops.push(rect.top);
      });
    }
    return tops.length === 1;
  }
  const descriptions = flows.filter(({ flow }) => flow.closest('.site-description'));
  function sizeDescriptions() {
    // Multicolumn intrinsic widths fill the parent. Measure natural vertical runs first.
    descriptions.forEach(({ text }) => {
      text.style.width = 'max-content';
      text.style.maxWidth = 'none';
      text.style.columnWidth = 'auto';
    });
    const sizes = descriptions.map(({ flow, text }) => ({
      natural: text.getBoundingClientRect().width,
      available: flow.clientWidth
    }));
    descriptions.forEach(({ text }, i) => {
      const size = sizes[i];
      text.style.width = Math.min(size.natural, size.available) + 'px';
      text.style.maxWidth = '100%';
      text.style.columnWidth = size.natural > size.available ? 'var(--line-length)' : 'auto';
    });
  }
  const compactReblogFlows = flows.filter(({ flow, nodes }) => {
    const body = flow.parentElement;
    return body.matches('.reblog-body') && !body.closest('.reblog-caption') &&
      [...body.children].filter(child => !child.hidden).length === 1 &&
      Array.from(body.textContent.trim()).length <= 120 &&
      !body.querySelector('h1,h2,h3,h4,h5,h6,blockquote,ul,ol,pre,table,figure,picture,img,video,audio,iframe,.reblog-trail,.npf_quote,.npf_chat');
  });
  function sizeCompactReblogs() {
    compactReblogFlows.forEach(({ flow, text }) => {
      flow.classList.add('reblog-compact-flow');
      if (text.scrollWidth > text.clientWidth + 1 || text.scrollHeight > text.clientHeight + 1) flow.classList.remove('reblog-compact-flow');
    });
  }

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

  let pending = false;
  function scheduleLayout() {
    if (pending) return;
    pending = true;
    requestAnimationFrame(() => {
      pending = false;
      sizeOriginalReblogImages();
      placeFigures();
      sizeDescriptions();
      sizeCompactReblogs();
      // Never resize the column's own inline dimension or measure dormant flows.
      const visibleFlows = flows.filter(part => part.active !== false && part.text.isConnected && !part.flow.hidden);
      const heights = visibleFlows.map(({ text }) => Math.ceil(Math.max(text.getBoundingClientRect().height, text.scrollHeight)) + 2);
      const centered = shortCaptions.map(singleLine);
      visibleFlows.forEach(({ flow }, i) => {
        flow.style.height = heights[i] + 'px';
        flow.classList.add('is-paginated');
      });
      shortCaptions.forEach((caption, i) => caption.classList.toggle('is-centered', centered[i]));
    });
  }
  if ('ResizeObserver' in window) {
    const observer = new ResizeObserver(scheduleLayout);
    flows.forEach(({ text }) => observer.observe(text));
    shortCaptions.forEach(caption => observer.observe(caption));
  }
  window.addEventListener('resize', scheduleLayout, { passive: true });
  document.addEventListener('load', event => {
    if (event.target instanceof HTMLImageElement && event.target.closest('.npf-gallery')) figureRevision++;
    scheduleLayout();
  }, true);
  if (document.fonts) {
    const fontsChanged = () => { figureRevision++; scheduleLayout(); };
    document.fonts.ready.then(fontsChanged);
    document.fonts.addEventListener('loadingdone', fontsChanged);
  }
  scheduleLayout();
})();

  // Reuse the existing gallery frame and measured placement for single images.
  // Move original nodes, retaining image links, ALT controls and loaded state.
  const answerImageScope = '.answer-original, .answer-replies';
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

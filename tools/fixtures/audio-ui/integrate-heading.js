      // A lone heading belongs with this single audio item, before flow capture.
      if (element && node.matches('figure.npf-audio')) {
        const meaningful = run.filter(item =>
          item.nodeType === Node.ELEMENT_NODE || item.textContent.trim());
        const singleAudio = container.querySelectorAll('figure.npf-audio').length === 1;
        if (singleAudio && meaningful.length === 1 &&
            meaningful[0].nodeType === Node.ELEMENT_NODE &&
            /^H[1-6]$/.test(meaningful[0].tagName)) {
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

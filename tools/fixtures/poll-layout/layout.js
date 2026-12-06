  // Explicitly identified descriptions let both comparison modes use the same nodes.
  document.querySelectorAll('.poll-unit').forEach(unit => {
    const poll = unit.querySelector(':scope > .poll-post');
    const description = unit.querySelector(':scope > .poll-description');
    if (!poll) return;
    if (document.body.dataset.pollMode === 'figure') {
      unit.classList.add('poll-figure-unit');
      const panel = document.createElement('div');
      panel.className = 'poll-figure-panel';
      panel.append(...poll.childNodes);
      poll.append(panel);
      description?.classList.add('post-caption');
    } else {
      unit.classList.add('poll-text-unit');
      const choices = [...poll.querySelectorAll(':scope > a.poll-row')];
      if (choices.length) {
        const list = document.createElement('ol');
        list.className = 'poll-choice-list';
        poll.insertBefore(list, choices[0]);
        choices.forEach(link => {
          const item = document.createElement('li');
          item.append(link);
          list.append(item);
        });
      }
    }
  });

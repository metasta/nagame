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

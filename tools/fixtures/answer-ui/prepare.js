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

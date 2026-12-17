  // Embedded media does not make every surrounding caption paragraph long.
  // Keep the adopted short-caption typography for each plain prose run.
  flows.forEach(({ flow, text }) => {
    if (!flow.closest('.reblog-caption') || flow.classList.contains('read-more-flow') ||
        captionInfo(text) || text.querySelector('.npf_quote, .npf_chat, .npf_quirky')) return;
    flow.classList.add('reblog-short-caption-flow');
    shortCaptions.push(text);
  });

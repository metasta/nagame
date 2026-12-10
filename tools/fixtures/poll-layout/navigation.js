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

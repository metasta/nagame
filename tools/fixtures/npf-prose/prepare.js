  document.querySelectorAll('.post-content a.read_more').forEach(link => {
    link.textContent = "\u3055\u3089\u306b\u8868\u793a";
  });
  // These fixtures identify NPF Body content separately from a legacy post title.
  document.querySelectorAll('.post-content h1, .post-content h2').forEach(heading => {
    heading.classList.add('npf-body-heading');
  });
  function npfReadMoreOnly(nodes) {
    const visible = nodes.filter(node => node.nodeType === Node.ELEMENT_NODE || node.textContent.trim());
    if (visible.length !== 1 || visible[0].nodeType !== Node.ELEMENT_NODE) return false;
    const element = visible[0];
    if (element.matches('a.read_more')) return true;
    return element.matches('p') && element.children.length === 1 &&
      element.firstElementChild.matches('a.read_more') &&
      element.textContent.trim() === element.firstElementChild.textContent.trim();
  }

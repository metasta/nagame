
(() => {
  'use strict';
  const root = document.documentElement;
  const select = document.getElementById('color-mode-select');
  const modes = ['auto', 'light', 'dark'];
  const labels = {"auto": "\u81ea\u52d5\uff08\u7aef\u672b\u306b\u5408\u308f\u305b\u308b\uff09", "light": "\u660e\u308b\u3044", "dark": "\u6697\u3044"};
  const initial = modes.includes(root.dataset.defaultColorMode) ? root.dataset.defaultColorMode : 'auto';
  function apply(mode) {
    root.dataset.colorMode = modes.includes(mode) ? mode : initial;
    select.value = root.dataset.colorMode;
    select.closest('label').title = '\u914d\u8272\uff1a' + labels[root.dataset.colorMode];
  }
  apply(root.dataset.colorMode);
  select.closest('label').hidden = false;
  select.addEventListener('change', () => {
    apply(select.value);
    try { localStorage.setItem('nagame-color-mode', select.value); } catch (_) { /* Keep this page usable. */ }
  });
  window.addEventListener('storage', event => {
    if (event.key === 'nagame-color-mode' || event.key === null) apply(event.newValue);
  });
})();

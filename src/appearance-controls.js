
(() => {
  'use strict';
  const root = document.documentElement;
  const select = document.getElementById('color-mode-select');
  const modes = ['auto', 'light', 'dark'];
  const initial = modes.includes(root.dataset.defaultColorMode) ? root.dataset.defaultColorMode : 'auto';
  function apply(mode) {
    root.dataset.colorMode = modes.includes(mode) ? mode : initial;
    select.value = root.dataset.colorMode;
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

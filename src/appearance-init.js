
// Apply a saved preference before the first styled paint; CSS handles OS changes.
(() => {
  try {
    const mode = localStorage.getItem('nagame-color-mode');
    if (['auto', 'light', 'dark'].includes(mode)) document.documentElement.dataset.colorMode = mode;
  } catch (_) { /* Reading remains available when storage is blocked. */ }
})();

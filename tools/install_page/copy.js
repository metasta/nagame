(() => {
  'use strict';
  const copyButton = document.getElementById('copy-theme');
  const saveButton = document.getElementById('save-theme');
  const selectButton = document.getElementById('select-theme');
  const sourcePanel = document.getElementById('source-panel');
  const source = document.getElementById('theme-source');
  const payload = document.getElementById('theme-payload');
  const status = document.getElementById('copy-status');
  if (!copyButton || !saveButton || !selectButton || !sourcePanel || !source || !payload || !status) return;

  function selectSource(message) {
    sourcePanel.open = true;
    source.focus();
    source.select();
    status.textContent = message;
  }
  selectButton.disabled = false;
  selectButton.addEventListener('click', () => {
    selectSource('HTMLをすべて選択しました。Command+CまたはCtrl+Cでコピーしてください。');
  });

  let bytes;
  let text;
  try {
    const binary = atob(payload.textContent.trim());
    bytes = Uint8Array.from(binary, character => character.charCodeAt(0));
    text = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(bytes);
    source.value = text;
  } catch (_) {
    status.textContent = 'テーマHTMLを準備できませんでした。下のソースを選んでコピーしてください。';
    sourcePanel.open = true;
    return;
  }

  copyButton.disabled = false;
  saveButton.disabled = false;
  copyButton.addEventListener('click', async () => {
    copyButton.disabled = true;
    status.textContent = 'コピーしています…';
    try {
      if (!navigator.clipboard || typeof navigator.clipboard.writeText !== 'function') throw new Error('unavailable');
      await navigator.clipboard.writeText(text);
      status.textContent = 'コピーしました。TumblrのHTML編集画面に貼り付けてください。';
    } catch (_) {
      selectSource('コピーできませんでした。選択したHTMLをCommand+CまたはCtrl+Cでコピーしてください。');
    } finally {
      copyButton.disabled = false;
    }
  });

  saveButton.addEventListener('click', () => {
    try {
      const blob = new Blob([bytes], { type: 'text/html;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'nagame-theme.html';
      link.hidden = true;
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      status.textContent = 'テーマHTMLのダウンロードを開始しました。';
    } catch (_) {
      selectSource('保存を開始できませんでした。選択したHTMLをCommand+CまたはCtrl+Cでコピーしてください。');
    }
  });
})();

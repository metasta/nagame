(() => {
  'use strict';
  const cases = JSON.parse(document.getElementById('aozora-cases').textContent);
  // Capture before the production script. It alone performs conversion/layout.
  const snapshots = cases.map(test => {
    const scope = document.getElementById('aozora-' + test.id);
    return {
      test, scope, text: scope.textContent,
      links: [...scope.querySelectorAll('a')].map(node => [node, node.getAttribute('href')]),
      protectedNodes: [...scope.querySelectorAll('ruby,pre,code,textarea,button,script')]
        .map(node => [node, node.innerHTML]),
      dangerousBefore: scope.querySelectorAll('img,iframe,svg').length
    };
  });
  document.addEventListener('DOMContentLoaded', () => {
    const reports = snapshots.map(snapshot => {
      const { test, scope, links, protectedNodes, dangerousBefore } = snapshot;
      const rubyCount = scope.querySelectorAll('ruby').length;
      const converted = rubyCount - (test.existing_ruby || 0);
      const failures = [];
      if (converted !== test.converted) failures.push('converted-count');
      if (test.code) {
        const spans = [...scope.querySelectorAll('code')].map(node => node.textContent);
        if (JSON.stringify(spans) !== JSON.stringify(test.code)) failures.push('literal-code');
        if (scope.querySelector('code :is(ruby,.tcy,.nagame-auto-number)')) failures.push('typeset-in-code');
      }
      if (test.panels) {
        const panels = [...scope.querySelectorAll('p.nagame-code-panel')].map(p => p.innerText.split('\n'));
        if (JSON.stringify(panels) !== JSON.stringify(test.panels)) failures.push('code-panel-lines');
      }
      if (test.unchanged && snapshot.text !== scope.textContent) failures.push('invalid-source-changed');
      if (links.some(([node, href]) => !scope.contains(node) || node.getAttribute('href') !== href)) failures.push('link-identity');
      if (protectedNodes.some(([node, html]) => !scope.contains(node) || node.innerHTML !== html)) failures.push('protected-identity');
      if (scope.querySelectorAll('img,iframe,svg').length !== dangerousBefore) failures.push('parsed-html');
      return { id: test.id, converted, failures };
    });
    const passed = reports.every(report => !report.failures.length);
    const converted = reports.reduce((sum, report) => sum + report.converted, 0);
    globalThis.NagameAozoraRubyAudit = { passed, converted, cases: reports, converter: 'production-only' };
    const status = document.getElementById('aozora-status');
    status.textContent = passed
      ? '\u5909\u63DB\u3057\u305F\u30EB\u30D3\u306F' + converted + '\u7D44\u3002\u4FDD\u6301\u306E\u691C\u67FB\u306F\u5168\u4EF6\u6210\u529F\u3002'
      : '\u4FDD\u6301\u306E\u691C\u67FB\u306B\u5931\u6557\u3057\u307E\u3057\u305F\u3002';
    document.documentElement.dataset.aozoraRubyReady = String(passed);
  }, { once: true });
})();

(() => {
  'use strict';
  const cases = JSON.parse(document.getElementById('aozora-cases').textContent);
  const reports = cases.map(test => {
    const scope = document.getElementById('aozora-' + test.id);
    const originalHTML = scope.innerHTML;
    const links = [...scope.querySelectorAll('a')].map(node => [node, node.getAttribute('href')]);
    const protectedNodes = [...scope.querySelectorAll('ruby,pre,code,textarea,button,script')]
      .map(node => [node, node.innerHTML]);
    const dangerousBefore = scope.querySelectorAll('img,iframe,svg').length;
    const first = NagameAozoraRubyPreview.convert(scope);
    const second = NagameAozoraRubyPreview.convert(scope);
    const failures = [];
    if (first.converted !== test.converted) failures.push('converted-count');
    if (second.converted !== 0) failures.push('second-pass');
    if (scope.querySelectorAll('ruby').length !== test.converted + (test.existing_ruby || 0)) failures.push('ruby-count');
    if (test.unchanged && originalHTML !== scope.innerHTML) failures.push('invalid-source-changed');
    if (links.some(([node, href]) => !scope.contains(node) || node.getAttribute('href') !== href)) failures.push('link-identity');
    if (protectedNodes.some(([node, html]) => !scope.contains(node) || node.innerHTML !== html)) failures.push('protected-identity');
    if (scope.querySelectorAll('img,iframe,svg').length !== dangerousBefore) failures.push('parsed-html');
    return { id: test.id, first, second, failures };
  });
  const passed = reports.every(report => !report.failures.length);
  const converted = reports.reduce((sum, report) => sum + report.first.converted, 0);
  globalThis.NagameAozoraRubyAudit = { passed, converted, cases: reports };
  const status = document.getElementById('aozora-status');
  status.textContent = passed
    ? '\u5909\u63DB\u3057\u305F\u30EB\u30D3\u306F' + converted + '\u7D44\u3002\u518D\u5B9F\u884C\u306F0\u7D44\u3002\u4FDD\u6301\u306E\u691C\u67FB\u306F\u5168\u4EF6\u6210\u529F\u3002'
    : '\u4FDD\u6301\u306E\u691C\u67FB\u306B\u5931\u6557\u3057\u307E\u3057\u305F\u3002';
  document.documentElement.dataset.aozoraRubyReady = String(passed);
})();

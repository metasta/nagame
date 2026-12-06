#!/usr/bin/env python3
"""Compare continuous reblog typography with entries that break by author."""
from __future__ import annotations

import argparse
from html import escape
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys


ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().with_name('fixtures')
BLOG = 'https://nagame-theme.tumblr.com'

AUTHOR_BEFORE = r'''<script>
(() => {
  const root = document.querySelector('.post-reading');
  const normalise = value => value.replace(/\s+/g, '');
  const authors = [...root.querySelectorAll('.reblog-author')].map(author => {
    const original = author.closest('.reblog-entry')?.classList.contains('is-original');
    const role = original ? '\u539f\u6295\u7a3f' : '\u8ffd\u8a18';
    const name = author.querySelector('.reblog-name');
    const copy = author.cloneNode(true);
    copy.querySelectorAll('.reblog-role').forEach(node => { node.textContent = role; });
    const details = [...author.querySelectorAll('a, .reblog-name, .reblog-role, .reblog-state')].map(node => ({
      node,
      text: normalise(node.matches('.reblog-role') ? role :
        node.matches('.reblog-author-link') && !node.textContent.trim() ? name?.textContent || '' : node.textContent),
      href: node.getAttribute('href')
    }));
    return { node: author, text: normalise(copy.textContent), details };
  });
  const excluded = '.post-title, .post-colophon, .post-date, .post-actions, script, style, template, noscript';
  // A heading may move into an existing audio figcaption. Compare content order,
  // while the reused base audit separately retains those container nodes.
  const order = [...root.querySelectorAll('p, a[href], blockquote, ul, ol, li, h1, h2, h3, h4, h5, h6, img, iframe, audio, video')]
    .filter(node => !node.closest(excluded) &&
      (node.matches('.reblog-author') || !node.closest('.reblog-author')));
  window.reblogAuthorAuditInput = { root, authors, order, normalise };
})();
</script>'''

AUTHOR_AFTER = r'''<script>
function reblogAuthorAuditCheck() {
  const audit = window.reblogAuthorAuditInput;
  const retained = node => node.isConnected && audit.root.contains(node);
  const ordered = nodes => nodes.every((node, i) => retained(node) &&
    (i === 0 || !!(nodes[i - 1].compareDocumentPosition(node) & Node.DOCUMENT_POSITION_FOLLOWING)));
  const result = {
    authorNodesRetained: audit.authors.every(author => retained(author.node) && author.details.every(detail => retained(detail.node))),
    authorTextRetained: audit.authors.every(author => audit.normalise(author.node.textContent) === author.text &&
      author.details.every(detail => audit.normalise(detail.node.textContent) === detail.text)),
    authorLinksRetained: audit.authors.every(author => author.details.every(detail => detail.node.getAttribute('href') === detail.href)),
    authorRoleStateRetained: audit.authors.every(author => author.details.filter(detail => detail.node.matches('.reblog-role, .reblog-state'))
      .every(detail => retained(detail.node) && audit.normalise(detail.node.textContent) === detail.text)),
    authorOrderRetained: ordered(audit.authors.map(author => author.node)),
    sourceOrderRetained: ordered(audit.order)
  };
  [document.body, audit.root, document.querySelector('.post-content')].filter(Boolean).forEach(node => {
    Object.entries(result).forEach(([key, value]) => { node.dataset[key] = String(value); });
    node.dataset.originalAuthorCount = String(audit.authors.length);
  });
  const expected = Number(document.body.dataset.expectedEmbedLoads || 0);
  const count = Number(document.documentElement.dataset.reblogEmbedLoads || 0);
  document.body.dataset.embedLoadCount = String(count);
  document.body.dataset.embedLoadsRetained = String(count === expected);
  document.body.dataset.activeEmbedFrames = String([...audit.root.querySelectorAll('iframe[srcdoc]')]
    .filter(frame => !frame.closest('.post-actions')).length);
  return result;
}
function reblogContinuousReady() {
  requestAnimationFrame(() => requestAnimationFrame(() => {
    reblogAuditCheck();
    reblogAuthorAuditCheck();
    document.body.dataset.reblogContinuousReady = String(innerWidth);
  }));
}
function reblogContinuousLoaded() {
  if (document.fonts) document.fonts.ready.then(reblogContinuousReady);
  else reblogContinuousReady();
}
if (document.readyState === 'complete') reblogContinuousLoaded();
else addEventListener('load', reblogContinuousLoaded, { once: true });
addEventListener('resize', reblogContinuousReady);
</script>'''


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError('Cannot load ' + str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def comparison_panel(case: dict, cases: list[dict], mode: str, base) -> str:
    filename = base.page_name(case)
    prefix = '../' if mode == 'separate' else ''
    modes = ''.join('<a href="' + prefix + directory + filename + '"' +
                    (' aria-current="page"' if mode == key else '') + '>' + label + '</a>'
                    for key, directory, label in [('continuous', '', '続けて組む'),
                                                  ('separate', 'separate/', '投稿者ごとに改段')])
    links = ''.join('<a href="' + base.page_name(item) + '"' +
                    (' aria-current="page"' if case['id'] == item['id'] else '') + '>' +
                    escape(item['label']) + '</a>' for item in cases if not item.get('internal'))
    return ('<aside class="reblog-audit shell"><h2>リブログ：' + escape(case['label']) + '</h2>'
            '<nav aria-label="組み方を選ぶ">' + modes + '</nav>'
            '<nav aria-label="リブログの見本を選ぶ">' + links + '</nav>'
            '<p>' + escape(case.get('description', '')) + '</p>'
            '<p>同じ本文を、続けて組む表示と投稿者ごとに改段する表示で比べます。'
            '短い画像キャプションの横組みと、媒体の独立表示は維持します。'
            'この見本の生成では、公開テーマ・投稿を変更しません。'
            '投稿者名は試験用です。引用・図版の出典と権利は本文・README.txt・assets内に記載しています。</p></aside>')


def insert_audits(page: str, base) -> str:
    page = base.insert_audit(page)
    scripts = [match for match in re.finditer(r'<script\b[^>]*>.*?</script\s*>', page, re.I | re.S)
               if 'function prepare(container)' in match.group()]
    if len(scripts) != 1:
        raise ValueError('Theme script boundary changed')
    position = scripts[0].start()
    return (page[:position] + AUTHOR_BEFORE + '\n' + page[position:]).replace('</body>', AUTHOR_AFTER + '</body>')


def build(root: Path, fixtures: Path, output: Path) -> None:
    root, fixtures, output = root.resolve(), fixtures.resolve(), output.resolve()
    sys.path.insert(0, str(root / 'tools'))
    import preview
    from figure_flow_preview import DESCRIPTION

    base = load_module(root / 'tools/reblog_preview.py', 'nagame_reblog_continuous_base')
    cases = json.loads((fixtures / 'cases.json').read_text(encoding='utf-8'))
    if not cases or len({base.page_name(case) for case in cases}) != len(cases):
        raise ValueError('Reblog fixtures must be nonempty and have unique ids')
    theme = (root / 'nagame-theme.html').read_text(encoding='utf-8')
    if base.CONTINUOUS_MARKER in theme and base.UI_MARKER not in theme:
        raise ValueError('The adopted continuous theme is missing its reblog typography marker')
    separate = base.design(theme, root / 'tools/fixtures/reblog-ui', 'proposed', source_root=root)
    if base.CONTINUOUS_MARKER in theme:
        continuous = theme
    else:
        transform = load_module(fixtures / 'template.py', 'nagame_reblog_continuous_template')
        continuous = transform.transform(separate, root)
    if not isinstance(continuous, str):
        raise TypeError('Continuous transform must return theme HTML')
    templates = {'continuous': continuous, 'separate': separate}
    posts = {case['id']: base.fixture_post(case, preview) for case in cases}
    for mode, directory in [('continuous', ''), ('separate', 'separate')]:
        template = templates[mode].replace(base.FONT_URL, 'assets/AsebiMincho2-Light.woff2')
        settings = preview.MetaSettings()
        settings.feed(template)
        context = dict(settings.defaults)
        context.update({
            'select:Font': preview.Raw(next(value for title, value in settings.fonts if title == 'Asebi2')),
            'select:LineLength': '26rem', 'if:InkBleed': '0', 'if:Ink bleed': '0',
            'Title': '長雨', 'Name': 'nagame-theme', 'Description': DESCRIPTION,
            'MetaDescription': '長雨：リブログの連続表示見本。', 'Favicon': 'assets/avatar.svg',
            'PortraitURL-96': 'assets/avatar.svg', 'AvatarShape': 'circle', 'RSS': BLOG + '/rss',
            'BlogURL': './index.html', 'BlogLanguage': 'ja', 'CopyrightYears': '2014–2026',
            'CustomCSS': preview.Raw(''), 'SearchQuery': '', '_pages': [],
            'PreviousPost': '', 'NextPost': '', 'PostSummary': 'リブログの表示見本',
            '_blocks': {'showtitle': True, 'showdescription': True, 'description': True, 'showavatar': True,
                        'indexpage': False, 'permalinkpage': True, 'postsummary': True,
                        'permalinkpagination': False, 'pagination': False, 'daypagination': False},
        })
        destination = output / directory
        destination.mkdir(parents=True, exist_ok=True)
        shutil.copytree(root / 'tools/fixtures/figure-flow/assets', destination / 'assets', dirs_exist_ok=True)
        if (fixtures / 'assets').is_dir():
            shutil.copytree(fixtures / 'assets', destination / 'assets', dirs_exist_ok=True)
        shutil.copy2(root / 'LICENSE.txt', destination / 'LICENSE.txt')
        shutil.copy2(fixtures / 'README.txt', destination / 'README.txt')
        nodes = preview.parse(template)
        for case in cases:
            index = bool(case.get('is_index', False))
            page = preview.render(nodes, {**context, '_posts': [posts[case['id']]],
                '_blocks': {**context['_blocks'], 'indexpage': index, 'permalinkpage': not index}})
            expected_loads = int('reblogEmbedLoads' in json.dumps(case, ensure_ascii=False))
            page = page.replace('<body', '<body data-reblog-audit="' + escape(case['id'], quote=True) +
                                '" data-reblog-mode="' + mode + '" data-expected-embed-loads="' + str(expected_loads) + '"', 1)
            page = page.replace('</head>', '<style id="tumblr-npf-defaults">' + preview.NPF_DEFAULT_CSS +
                                '</style><style id="reblog-audit-ui">' + base.PANEL_CSS + '</style></head>')
            anchor = '<nav class="site-nav shell"'
            if page.count(anchor) != 1:
                raise ValueError('Theme navigation boundary changed')
            page = page.replace(anchor, comparison_panel(case, cases, mode, base) + '\n' + anchor, 1)
            page = page.replace('href="/"', 'href="' + BLOG + '/"').replace('action="/search"', 'action="' + BLOG + '/search"')
            page = page.replace('href="/archive"', 'href="' + BLOG + '/archive"')
            page = re.sub(r'href="(/day/[^\"]*)"', lambda match: 'href="' + BLOG + match[1] + '"', page)
            (destination / base.page_name(case)).write_text(insert_audits(page, base), encoding='utf-8')
    print(f'{len(cases) * 2} pages: {output}')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, default=ROOT)
    parser.add_argument('--fixtures', type=Path)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    fixtures = args.fixtures or (FIXTURES if (FIXTURES / 'cases.json').is_file()
                                else args.source_root / 'tools/fixtures/reblog-continuous')
    build(args.source_root, fixtures, args.output_dir)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Compare a pre-adoption theme with reblog entries that break by author."""
from __future__ import annotations

import argparse
from copy import deepcopy
from html import escape
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parent.parent
UI_MARKER = 'Adopted reblog typography.'
CONTINUOUS_MARKER = 'Adopted continuous reblog typography.'
BLOG = 'https://nagame-theme.tumblr.com'
FONT_URL = 'https://metasta.github.io/back-in-type-continued/assets/fonts/AsebiMincho2-Light.woff2'
HTML_FIELDS = {
    'Body', 'Caption', 'Description', 'Question', 'Answer', 'Replies', 'Asker',
    'Answerer', 'Quote', 'Source', 'LinkOpenTag', 'LinkCloseTag',
    'PhotoLinkOpenTag', 'PhotoLinkCloseTag', 'AudioPlayer', 'AudioEmbed',
    'AudioEmbed-250', 'AudioEmbed-400', 'AudioEmbed-500', 'AudioEmbed-640',
    'Video-250', 'Video-400', 'Video-500', 'Video-700', 'PostNotes',
}
PANEL_CSS = '''
.reblog-audit { margin:0 auto 1rem; padding:1rem 0; border-bottom:1px solid var(--rule); font:.8125rem/1.7 var(--font-ui); color:var(--muted); writing-mode:horizontal-tb; }
.reblog-audit h2 { margin:0 0 .5rem; font:600 .875rem/1.6 var(--font-ui); color:var(--ink); }
.reblog-audit nav { display:flex; flex-wrap:wrap; gap:.4rem; margin:.5rem 0; }
.reblog-audit nav a { display:block; padding:.25rem .6rem; border:1px solid var(--rule); border-radius:3px; color:inherit; text-decoration:none; }
.reblog-audit nav a[aria-current] { border-color:var(--ink); color:var(--ink); background:color-mix(in srgb,var(--ink) 5%,var(--paper)); }
.reblog-audit p { margin:.5rem 0; }
@media print { .reblog-audit { display:none; } }
'''
BEFORE = '''<script>
(() => {
  const root = document.querySelector('.post-reading');
  // Author headings and controls may gain a different display label in the prototype.
  const excluded = '.post-title, .reblog-author, .reblog-label, .reblog-role, [data-reblog-ui], [data-reblog-label], .post-colophon, .post-date, .post-actions';
  const normalise = value => value.replace(/\\s+/g, '');
  const fallbackNodes = new Set();
  const fallbacks = [...root.querySelectorAll('template.reblog-fallback-source')].map(source => {
    const nodes = [];
    const walker = document.createTreeWalker(source.content, NodeFilter.SHOW_ALL);
    while (walker.nextNode()) {
      nodes.push(walker.currentNode);
      fallbackNodes.add(walker.currentNode);
    }
    return {
      source, nodes,
      text: nodes.filter(node => node.nodeType === Node.TEXT_NODE).map(node => [node, normalise(node.data)]),
      attributes: nodes.filter(node => node.nodeType === Node.ELEMENT_NODE).map(node =>
        [node, ['src', 'alt', 'href', 'srcdoc'].filter(name => node.hasAttribute(name)).map(name => [name, node.getAttribute(name)])]),
    };
  });
  const relevant = node => !node.closest(excluded + ', script, style, template, noscript') &&
    !fallbackNodes.has(node);
  function textNodes() {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (walker.nextNode()) {
      const node = walker.currentNode;
      if (!fallbackNodes.has(node) && node.parentElement && relevant(node.parentElement) && normalise(node.data)) nodes.push(node);
    }
    return nodes;
  }
  const originalText = textNodes();
  const imageNodes = [...root.querySelectorAll('img')].filter(relevant);
  const linkNodes = [...root.querySelectorAll('a[href]')].filter(relevant);
  window.reblogAuditNodes = [...root.querySelectorAll('p, a, blockquote, ul, ol, li, h1, h2, h3, h4, h5, h6, img, iframe, audio, video, source, figure, figcaption, picture, ruby, rt, rp, br, strong, em')].filter(relevant);
  window.reblogAuditInput = {
    root, textNodes, normalise,
    text: normalise(originalText.map(node => node.data).join('')),
    originalText: originalText.map(node => [node, normalise(node.data)]),
    images: imageNodes.map(node => [node, node.getAttribute('src'), node.getAttribute('alt')]),
    links: linkNodes.map(node => [node, node.getAttribute('href')]),
    titles: [...root.querySelectorAll('.post-title')].map(node => ({
      node, text: node.textContent,
      links: [...node.querySelectorAll('a')].map(link => [link, link.getAttribute('href')]),
    })),
    fallbacks,
  };
})();
</script>'''
AFTER = '''<script>
function reblogAuditCheck() {
  const audit = window.reblogAuditInput;
  const retained = node => node.isConnected && audit.root.contains(node);
  const result = {
    nodesRetained: window.reblogAuditNodes.every(retained),
    textRetained: audit.originalText.every(([node, text]) => retained(node) && audit.normalise(node.data) === text) &&
      audit.normalise(audit.textNodes().map(node => node.data).join('')) === audit.text,
    imagesRetained: audit.images.every(([node, src, alt]) => retained(node) && node.getAttribute('src') === src && node.getAttribute('alt') === alt),
    linksRetained: audit.links.every(([node, href]) => retained(node) && node.getAttribute('href') === href),
    titleRetained: audit.titles.every(title => retained(title.node) && title.node.textContent === title.text &&
      title.links.every(([node, href]) => retained(node) && node.getAttribute('href') === href)),
    fallbackRetained: audit.fallbacks.every(fallback => retained(fallback.source) &&
      fallback.nodes.every(node => fallback.source.content.contains(node) || retained(node)) &&
      fallback.text.every(([node, text]) => audit.normalise(node.data) === text) &&
      fallback.attributes.every(([node, attributes]) => attributes.every(([name, value]) => node.getAttribute(name) === value))),
  };
  [audit.root, document.querySelector('.post-content')].filter(Boolean).forEach(node => {
    Object.entries(result).forEach(([key, value]) => { node.dataset[key] = String(value); });
    node.dataset.originalImageCount = String(audit.images.length);
    node.dataset.originalLinkCount = String(audit.links.length);
    node.dataset.fallbackCount = String(audit.fallbacks.length);
  });
  return result;
}
requestAnimationFrame(reblogAuditCheck);
addEventListener('resize', () => requestAnimationFrame(reblogAuditCheck));
function reblogAuditReady() {
  requestAnimationFrame(() => requestAnimationFrame(() => {
    reblogAuditCheck();
    document.body.dataset.reblogLayoutReady = String(innerWidth);
  }));
}
if (document.fonts) document.fonts.ready.then(reblogAuditReady);
else reblogAuditReady();
addEventListener('resize', reblogAuditReady);
</script>'''


def comparison_baseline(theme: str, source_root: Path | None = None) -> str:
    """Use the frozen input when reblog typography is already adopted."""
    if UI_MARKER not in theme and CONTINUOUS_MARKER not in theme:
        return theme
    root = (source_root if source_root is not None else ROOT).resolve()
    path = root / 'tools/fixtures/reblog-baseline.html'
    if not path.is_file():
        raise FileNotFoundError('Adopted reblog comparisons require the saved pre-adoption baseline: ' + str(path))
    baseline = path.read_text(encoding='utf-8')
    if UI_MARKER in baseline or CONTINUOUS_MARKER in baseline:
        raise ValueError('The saved reblog baseline already contains adopted reblog typography: ' + str(path))
    return baseline


def design(theme: str, fixtures: Path, mode: str, source_root: Path | None = None) -> str:
    """Compare the original input with only the fixture's author-break design."""
    if mode not in {'current', 'proposed'}:
        raise ValueError('Unknown comparison mode: ' + mode)
    theme = comparison_baseline(theme, source_root)
    if mode == 'current':
        return theme
    path = fixtures / 'template.py'
    if not path.is_file():
        raise FileNotFoundError('The proposed reblog design requires: ' + str(path))
    spec = importlib.util.spec_from_file_location('nagame_reblog_prototype', path)
    if spec is None or spec.loader is None:
        raise ImportError('Cannot load the reblog prototype: ' + str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    transformed = module.transform(theme)
    if not isinstance(transformed, str):
        raise TypeError('fixtures/template.py transform(theme) must return HTML text')
    return transformed


def raw_attributes(attributes: dict, preview) -> dict:
    """Decode trusted HTML fields while keeping text and block predicates typed."""
    result = {}
    for name, value in attributes.items():
        if name == '_blocks':
            result[name] = {key.removeprefix('block:').casefold(): flag for key, flag in value.items()}
        elif name == '_reblogs':
            entries = []
            for entry in value:
                fields = {key: val for key, val in entry.items() if key not in {'attrs', 'blocks'}}
                fields.update(entry.get('attrs', {}))
                fields['_blocks'] = {**fields.get('_blocks', {}), **entry.get('blocks', {})}
                # Do not inherit the outer post's permalink or body for a broken item.
                entries.append(raw_attributes({'Username': '', 'Permalink': '', 'Body': '', **fields}, preview))
            result[name] = entries
        elif name in HTML_FIELDS:
            result[name] = preview.Raw(value) if isinstance(value, str) else (preview.Raw('') if value is None else value)
        else:
            result[name] = value
    return result


def fixture_post(case: dict, preview) -> dict:
    post_type = case.get('post_type', case.get('_type', case.get('attrs', {}).get('_type', 'text')))
    samples = preview.fixtures()
    post = deepcopy(next((sample for sample in samples if sample['_type'] == post_type), samples[0]))
    # Reuse ordinary post metadata without leaking stock prose into a new case.
    post.update({field: preview.Raw('') for field in HTML_FIELDS})
    filename = page_name(case)
    post.update({
        '_type': post_type, 'PostType': post_type, 'Title': '',
        'PostID': 'reblog-' + case['id'], 'PostTitle': 'リブログの表示見本',
        'PostSummary': 'リブログの表示見本', 'TagsAsClasses': '',
        'Permalink': filename, 'RelativePermalink': filename,
        'Body': preview.Raw(''), 'Caption': preview.Raw(''), 'Description': preview.Raw(''),
        'ReplyCount': '0', 'ReblogCount': '0', 'LikeCount': '0',
        'NoteCount': '0', 'NoteCountWithLabel': '0件のリアクション',
        'Year': '2026', 'MonthNumber': '12', 'MonthNumberWithZero': '12',
        'DayOfMonth': '5', 'DayOfMonthWithZero': '05',
        '_tags': [{'Tag': tag, 'TagURL': BLOG + '/tagged/' + preview.quote(tag)} for tag in ('リブログ', '長雨')],
        '_blocks': {'date': True, 'notreblog': False, 'rebloggedfrom': True, 'postnotes': False},
        '_reblogs': [], '_photos': [], '_lines': [],
    })
    if post_type in {'photo', 'panorama'}:
        photo = 'assets/hiroshige-jp1293.jpg'
        post.update({
            'PhotoURL-1280': photo, 'PhotoURL-HighRes': photo,
            'PhotoWidth-1280': '3325', 'PhotoHeight-1280': '2302',
            'PhotoAlt': '参考図版：歌川広重 Hibiscus Mutabilis and Jay',
            'LinkOpenTag': preview.Raw('<a href="' + photo + '">'), 'LinkCloseTag': preview.Raw('</a>'),
        })
    attributes = {key: value for key, value in case.items()
                  if key not in {'id', 'label', 'description', 'post_type', 'attrs', 'blocks', 'expected', 'is_index', 'reblogs'}}
    attributes.update(case.get('attrs', {}))
    attributes['_blocks'] = {**post['_blocks'], **attributes.get('_blocks', {}), **case.get('blocks', {})}
    attributes.setdefault('_reblogs', case.get('reblogs', []))
    post.update(raw_attributes(attributes, preview))
    return post


def page_name(case: dict) -> str:
    identifier = case['id']
    if not re.fullmatch(r'[a-zA-Z0-9_-]+', identifier):
        raise ValueError('Unsafe fixture page id: ' + repr(identifier))
    return 'index.html' if identifier == 'index' else identifier + '.html'


def insert_audit(page: str) -> str:
    scripts = [match for match in re.finditer(r'<script\b[^>]*>.*?</script\s*>', page, re.I | re.S)
               if 'function prepare(container)' in match.group()]
    if len(scripts) != 1:
        raise ValueError('Theme script boundary changed')
    position = scripts[0].start()
    return (page[:position] + BEFORE + '\n' + page[position:]).replace('</body>', AFTER + '</body>')


def comparison_panel(case: dict, cases: list[dict], mode: str) -> str:
    filename = page_name(case)
    prefix = '../' if mode == 'current' else ''
    modes = ''.join('<a href="' + prefix + directory + filename + '"' +
                    (' aria-current="page"' if mode == key else '') + '>' + label + '</a>'
                    for key, directory, label in [('proposed', '', '投稿者ごとに改段'), ('current', 'current/', '採用前')])
    links = ''.join('<a href="' + page_name(item) + '"' +
                    (' aria-current="page"' if item['id'] == case['id'] else '') + '>' + escape(item['label']) + '</a>'
                    for item in cases)
    return ('<aside class="reblog-audit shell"><h2>リブログ：' + escape(case['label']) + '</h2>'
            '<nav aria-label="組み方を選ぶ">' + modes + '</nav>'
            '<nav aria-label="リブログの見本を選ぶ">' + links + '</nav>'
            '<p>' + escape(case.get('description', '')) + '</p>'
            '<p>採用前の組み方と投稿者ごとに改段する組み方を比較するローカルの表示見本です。この生成では公開テーマ・投稿を変更しません。'
            '試験用の投稿者名と既存の引用・参考図版を組み合わせています。素材の出典と権利は本文・README.txt・assets内に記載しています。</p></aside>')


def build(root: Path, fixtures: Path, output: Path) -> None:
    root, fixtures, output = root.resolve(), fixtures.resolve(), output.resolve()
    sys.path.insert(0, str(root / 'tools'))
    import preview
    from figure_flow_preview import DESCRIPTION

    cases = json.loads((fixtures / 'cases.json').read_text(encoding='utf-8'))
    if isinstance(cases, dict):
        cases = cases['cases']
    if not cases:
        raise ValueError('At least one reblog fixture is required')
    names = [page_name(case) for case in cases]
    if len(set(names)) != len(names):
        raise ValueError('Reblog fixture ids must be unique')
    theme = (root / 'nagame-theme.html').read_text(encoding='utf-8')
    templates = {mode: design(theme, fixtures, mode, source_root=root).replace(FONT_URL, 'assets/AsebiMincho2-Light.woff2')
                 for mode in ('proposed', 'current')}
    posts = {case['id']: fixture_post(case, preview) for case in cases}
    for mode, directory in [('proposed', ''), ('current', 'current')]:
        settings = preview.MetaSettings()
        settings.feed(templates[mode])
        context = dict(settings.defaults)
        context.update({
            'select:Font': preview.Raw(next(value for title, value in settings.fonts if title == 'Asebi2')),
            'select:LineLength': '26rem', 'if:InkBleed': '0', 'if:Ink bleed': '0',
            'Title': '長雨', 'Name': 'nagame-theme', 'Description': DESCRIPTION,
            'MetaDescription': '長雨：リブログの表示見本。', 'Favicon': 'assets/avatar.svg',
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
        nodes = preview.parse(templates[mode])
        for case in cases:
            index = bool(case.get('is_index', False))
            page = preview.render(nodes, {**context, '_posts': [posts[case['id']]],
                '_blocks': {**context['_blocks'], 'indexpage': index, 'permalinkpage': not index}})
            page = page.replace('<body', '<body data-reblog-audit="' + escape(case['id'], quote=True) +
                                '" data-reblog-mode="' + mode + '"', 1)
            page = page.replace('</head>', '<style id="tumblr-npf-defaults">' + preview.NPF_DEFAULT_CSS +
                                '</style><style id="reblog-audit-ui">' + PANEL_CSS + '</style></head>')
            anchor = '<nav class="site-nav shell"'
            if page.count(anchor) != 1:
                raise ValueError('Theme navigation boundary changed')
            page = page.replace(anchor, comparison_panel(case, cases, mode) + '\n' + anchor, 1)
            page = page.replace('href="/"', 'href="' + BLOG + '/"').replace('action="/search"', 'action="' + BLOG + '/search"')
            page = page.replace('href="/archive"', 'href="' + BLOG + '/archive"')
            page = re.sub(r'href="(/day/[^\"]*)"', lambda match: 'href="' + BLOG + match[1] + '"', page)
            (destination / page_name(case)).write_text(insert_audit(page), encoding='utf-8')
    print(f'{len(cases) * 2} pages: {output}')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, default=ROOT)
    parser.add_argument('--fixtures', type=Path)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    local_fixtures = Path(__file__).resolve().with_name('fixtures')
    fixtures = args.fixtures or (local_fixtures if (local_fixtures / 'cases.json').is_file()
                                else args.source_root / 'tools/fixtures/reblog-ui')
    build(args.source_root, fixtures, args.output_dir)


if __name__ == '__main__':
    main()

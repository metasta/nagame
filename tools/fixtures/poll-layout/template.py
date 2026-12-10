"""Compare a poll as a framed medium or as part of the normal reading flow."""
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent

def transform(theme: str, mode: str) -> str:
    if mode not in {'figure', 'text'}:
        raise ValueError('Unknown poll layout: ' + mode)
    start = "  document.querySelectorAll('.poll-post').forEach(poll => {"
    end = "  // Keep the full thumbnail visible instead of putting its title over the image."
    if theme.count(start) != 1 or theme.count(end) != 1:
        raise ValueError('Poll navigation boundary changed')
    a, b = theme.index(start), theme.index(end)
    theme = theme[:a] + (FIXTURES / 'navigation.js').read_text() + (FIXTURES / 'layout.js').read_text() + theme[b:]
    if mode == 'text':
        old = ', .npf-link-block, .poll-post, .tmblr-embed,'
        if theme.count(old) != 1:
            raise ValueError('Media selector boundary changed')
        theme = theme.replace(old, ', .npf-link-block, .tmblr-embed,', 1)
    else:
        anchor = '      const trail = element && node.matches(\'.reblog-trail\');'
        if anchor not in theme:
            anchor = "      const trail = element && node.matches('.reblog-trail:not(.reblog-inline-trail)');"
        if theme.count(anchor) != 1:
            raise ValueError('Preparation boundary changed')
        # Captions are classified by the same captionInfo/shortCaptions code as photos.
        skip = """      if (element && node.matches('.poll-description.post-caption')) {
        flush();
        parts.push({ kind: 'barrier', node });
        return;
      }
"""
        theme = theme.replace(anchor, skip + anchor, 1)
    return theme.replace('</style>', (FIXTURES / (mode + '.css')).read_text() + '\n</style>', 1)

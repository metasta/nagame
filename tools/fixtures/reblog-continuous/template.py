"""Continue native reblog prose across authors without forcing a fresh band."""
from pathlib import Path
FIXTURES = Path(__file__).resolve().parent
ADOPTION_MARKER = 'Adopted continuous reblog typography.'

def replace_once(theme, old, new):
    if theme.count(old) != 1:
        raise ValueError('Reblog stream boundary changed: ' + old[:100])
    return theme.replace(old, new, 1)

def transform(theme: str, source_root: Path) -> str:
    if ADOPTION_MARKER in theme:
        return theme
    if 'Adopted reblog typography.' not in theme:
        raise ValueError('Apply the adopted reblog typography before the continuous transform')
    # Input already has the accepted reblog typography applied.
    theme = replace_once(theme, "const mediaSelector = 'figure,", "const mediaSelector = '.reblog-credited-media, figure,")
    theme = replace_once(theme, '  const shortCaptions = [];', (FIXTURES/'stream.js').read_text()+'  const shortCaptions = [];')
    old = "      const trail = element && node.matches('.reblog-trail');"
    new = "      const trail = element && node.matches('.reblog-trail:not(.reblog-inline-trail)');"
    theme = replace_once(theme, old, new)
    old = '''          node.querySelectorAll('.reblog-body').forEach(body => {
            if (body.closest('.reblog-trail') === node && !body.closest('.reblog-entry[hidden]')) prepare(body);
          });'''
    new = '''          if (node.matches('.reblog-stream')) prepare(node);
          else node.querySelectorAll('.reblog-body, .reblog-reading-stream').forEach(body => {
            if (body.closest('.reblog-trail') === node && !body.closest('.reblog-entry[hidden]')) prepare(body);
          });'''
    theme = replace_once(theme, old, new)
    old = "      if (entries.length) {\n        if (fallback) fallback.hidden = true;"
    new = "      const streams = [...caption.querySelectorAll(':scope > .reblog-trail > .reblog-reading-stream')];\n      if (entries.length || streams.length) {\n        if (fallback) fallback.hidden = true;\n        streams.forEach(prepare);"
    theme = replace_once(theme, old, new)
    # Hidden empty entries retain their DOM order when a surrounding text run
    # moves, but cannot create a visible flow on their own.
    old = "      if (!run.some(node => node.nodeType === Node.ELEMENT_NODE ? !node.matches('.answer-person[hidden]') : node.textContent.trim())) {"
    new = old.replace(".answer-person[hidden]", ".answer-person[hidden], .reblog-entry[hidden]")
    theme = replace_once(theme, old, new)
    # Image placement can move an original text run during a resize. Keep an
    # active author/source link focused when its node stays in the same stream.
    old = '    figureLayoutKey = key;\n    for (const group of figureGroups) {'
    new = "    figureLayoutKey = key;\n    const focusBefore = document.activeElement;\n    const keepStreamFocus = focusBefore?.closest('.reblog-stream');\n    for (const group of figureGroups) {"
    theme = replace_once(theme, old, new)
    old = '    }\n  }\n  function singleLine(caption) {'
    new = "    }\n    if (keepStreamFocus && focusBefore.isConnected && document.activeElement !== focusBefore) {\n      focusBefore.focus({ preventScroll: true });\n    }\n  }\n  function singleLine(caption) {"
    theme = replace_once(theme, old, new)
    # Native wrapper boundaries remain only where media requires them. Retain
    # fallback nodes in their inert template even after entries were flattened.
    old = '.reblog-caption:has(> .reblog-trail > .reblog-entry:not([hidden])) > .reblog-fallback,'
    new = '.reblog-caption:has(> .reblog-trail > :is(.reblog-entry:not([hidden]), .reblog-reading-stream)) > .reblog-fallback,'
    theme = replace_once(theme, old, new)
    old = '.reblog-trail:not(:has(> .reblog-entry:not([hidden]))) { display: none; }'
    new = '.reblog-trail:not(.reblog-stream):not(:has(> .reblog-entry:not([hidden]), > .reblog-reading-stream)) { display: none; }'
    theme = replace_once(theme, old, new)
    return replace_once(theme, '</style>', '/* '+ADOPTION_MARKER+' */\n'+(FIXTURES/'stream.css').read_text()+'\n</style>')

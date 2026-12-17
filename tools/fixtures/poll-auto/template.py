"""Measure and reflow captionless poll panels into remaining reading space."""
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent

def replace_once(theme, old, new):
    if theme.count(old) != 1:
        raise ValueError('Theme boundary changed: ' + old[:100])
    return theme.replace(old, new, 1)

def transform(theme: str, mode: str) -> str:
    if mode not in {'auto', 'independent'}:
        raise ValueError('Unknown poll placement: ' + mode)
    start = "  document.querySelectorAll('.poll-post').forEach(poll => {"
    end = '  // Keep the full thumbnail visible instead of putting its title over the image.'
    if theme.count(start) != 1 or theme.count(end) != 1:
        raise ValueError('Poll navigation boundary changed')
    a, b = theme.index(start), theme.index(end)
    theme = theme[:a] + (FIXTURES/'navigation.js').read_text() + (FIXTURES/'layout.js').read_text() + theme[b:]
    anchor = "      const trail = element && node.matches('.reblog-trail');"
    if anchor not in theme:
        anchor = "      const trail = element && node.matches('.reblog-trail:not(.reblog-inline-trail)');"
    skip = """      if (element && node.matches('.poll-description.post-caption')) {
        flush();
        parts.push({ kind: 'barrier', node });
        return;
      }
"""
    theme = replace_once(theme, anchor, skip + anchor)
    anchor = "          } else parts.push({ kind: 'barrier', node });"
    new = """          } else if (node.matches('.poll-post.poll-figure') &&
                     node.dataset.hasCaption !== 'true' && container.closest('.post-content')) {
            const inset = document.createElement('div');
            inset.className = 'npf-inband poll-inband';
            const cursor = document.createElement('span');
            cursor.className = 'npf-cursor';
            cursor.setAttribute('aria-hidden', 'true');
            parts.push({ kind: 'poll', poll: node, block, inset, cursor });
          } else parts.push({ kind: 'barrier', node });"""
    theme = replace_once(theme, anchor, new)
    theme = replace_once(theme, "    if (parts.some(part => part.kind === 'gallery')) figureGroups.push({ container, parts });",
                         "    if (parts.some(part => part.kind === 'gallery' || part.kind === 'poll')) figureGroups.push({ container, parts });")
    theme = replace_once(theme, '  function placeFigures() {', (FIXTURES/'placement.js').read_text()+'  function placeFigures() {')
    anchor = "          restoreFigureRows(part);\n        }\n      });\n      let active = null;"
    new = """          restoreFigureRows(part);
        } else if (part.kind === 'poll') {
          part.block.append(part.poll);
          part.block.hidden = false;
          part.inset.remove();
        }
      });
      let active = null;"""
    theme = replace_once(theme, anchor, new)
    anchor = "          if (!continueText) active = null;\n        } else {"
    new = """          if (!continueText) active = null;
        } else if (part.kind === 'poll') {
          continueText = placePoll(part, active);
          if (!continueText) active = null;
        } else {"""
    theme = replace_once(theme, anchor, new)
    if "    const keepStreamFocus = focusBefore?.closest('.reblog-stream');" in theme:
        theme = replace_once(theme,
            "    const keepStreamFocus = focusBefore?.closest('.reblog-stream');",
            "    const keepStreamFocus = focusBefore?.closest('.reblog-stream') || focusBefore?.closest('.post-content')?.querySelector('.poll-post');")
    else:
        theme = replace_once(theme, '    figureLayoutKey = key;\n    for (const group of figureGroups) {',
                             """    figureLayoutKey = key;
        const focusBefore = document.activeElement;
        const keepPollFocus = focusBefore?.closest('.post-content')?.querySelector('.poll-post');
        for (const group of figureGroups) {""")
        theme = replace_once(theme, '    }\n  }\n  function singleLine(caption) {',
                             """    }
        if (keepPollFocus && focusBefore.isConnected && document.activeElement !== focusBefore) {
          focusBefore.focus({ preventScroll: true });
        }
      }
      function singleLine(caption) {""")
    return replace_once(theme, '</style>', (FIXTURES/'prototype.css').read_text()+'\n</style>')

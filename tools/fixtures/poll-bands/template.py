"""Compare bounded captionless poll rows with the previous height-limited trial."""
from pathlib import Path
import importlib.util

FIXTURES = Path(__file__).resolve().parent

def replace_once(theme, old, new):
    if theme.count(old) != 1:
        raise ValueError('Theme boundary changed: ' + old[:100])
    return theme.replace(old, new, 1)

def transform(theme: str, mode: str, source_root: Path) -> str:
    if mode not in {'revised', 'previous'}:
        raise ValueError('Unknown poll row comparison: ' + mode)
    path = source_root / 'tools/fixtures/poll-auto/template.py'
    spec = importlib.util.spec_from_file_location('nagame_previous_poll_trial', path)
    base = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    theme = base.transform(theme, 'auto')
    if mode == 'previous':
        return replace_once(theme, "document.body.dataset.pollMode !== 'auto'", "document.body.dataset.pollMode !== 'previous'")
    theme = replace_once(theme, "} else parts.push({ kind: 'barrier', node });",
                         "} else parts.push({ kind: 'barrier', node, block });")
    theme = replace_once(theme, '  function placeFigures() {', (FIXTURES/'rows.js').read_text()+'  function placeFigures() {')
    anchor = '    for (const group of figureGroups) {\n      // Keep every original node and wrapper.'
    # This trial changes poll-only groups; the existing image path remains intact.
    addition = """    for (const group of figureGroups) {
      if (group.parts.some(part => part.kind === 'poll') &&
          !group.parts.some(part => part.kind === 'gallery')) {
        placePollRows(group);
        continue;
      }
      // Keep every original node and wrapper."""
    theme = replace_once(theme, anchor, addition)
    return replace_once(theme, '</style>', (FIXTURES/'rows.css').read_text()+'\n</style>')

"""Use the final prose band and independently display polls without body neighbours."""
from pathlib import Path
import importlib.util

FIXTURES = Path(__file__).resolve().parent

def replace_once(theme, old, new):
    if theme.count(old) != 1:
        raise ValueError('Theme boundary changed: ' + old[:100])
    return theme.replace(old, new, 1)

def transform(theme: str, mode: str, source_root: Path) -> str:
    if mode not in {'tail', 'previous'}:
        raise ValueError('Unknown final-band comparison: ' + mode)
    previous = source_root / 'tools/fixtures/poll-bands'
    spec = importlib.util.spec_from_file_location('nagame_prior_poll_rows', previous/'template.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    theme = module.transform(theme, 'revised', source_root)
    if mode == 'previous':
        return theme
    theme = replace_once(theme, (previous/'rows.js').read_text(), (FIXTURES/'rows.js').read_text())
    theme = replace_once(theme, (previous/'rows.css').read_text(), (FIXTURES/'rows.css').read_text())
    # Captioned image rows already stay independent in the existing image rule.
    # Keep their wrappers fixed while applying the poll-neighbour rule between them.
    old = "!group.parts.some(part => part.kind === 'gallery')"
    new = "!group.parts.some(part => part.kind === 'gallery' && !part.gallery.querySelector('figcaption'))"
    return replace_once(theme, old, new)

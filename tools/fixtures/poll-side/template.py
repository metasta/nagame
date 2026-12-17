"""Arrange neighbouring prose in several fixed-length bands beside tall polls."""
from pathlib import Path
import importlib.util

FIXTURES = Path(__file__).resolve().parent

def replace_once(theme, old, new):
    if theme.count(old) != 1:
        raise ValueError('Theme boundary changed: ' + old[:100])
    return theme.replace(old, new, 1)

def transform(theme: str, mode: str, source_root: Path) -> str:
    if mode not in {'side', 'previous'}:
        raise ValueError('Unknown tall-poll comparison: ' + mode)
    previous = source_root / 'tools/fixtures/poll-tail'
    spec = importlib.util.spec_from_file_location('nagame_prior_poll_tail', previous/'template.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    theme = module.transform(theme, 'tail', source_root)
    if mode == 'previous': return theme
    return replace_once(theme, (previous/'rows.js').read_text(), (FIXTURES/'rows.js').read_text())

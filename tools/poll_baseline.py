"""Select the frozen input for historical poll typography comparisons."""
from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
POLL_MARKER = 'Adopted poll typography.'


def comparison_baseline(theme: str, source_root: Path | None = None) -> str:
    """Require an unadopted saved baseline when the source includes poll changes."""
    if POLL_MARKER not in theme:
        return theme
    root = Path(source_root if source_root is not None else ROOT).resolve()
    path = root / 'tools/fixtures/poll-baseline.html'
    if not path.is_file():
        raise FileNotFoundError('Adopted poll comparisons require the saved pre-adoption baseline: ' + str(path))
    baseline = path.read_text(encoding='utf-8')
    if POLL_MARKER in baseline:
        raise ValueError('The saved poll baseline already contains adopted poll typography: ' + str(path))
    return baseline

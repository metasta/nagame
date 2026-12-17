"""Local comparison transformation for Tumblr's native poll links."""
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent

def transform(theme: str) -> str:
    start = "  document.querySelectorAll('.poll-post').forEach(poll => {"
    end = "  // Keep the full thumbnail visible instead of putting its title over the image."
    if theme.count(start) != 1 or theme.count(end) != 1:
        raise ValueError('Poll preparation boundary changed')
    first, last = theme.index(start), theme.index(end)
    theme = theme[:first] + (FIXTURES / 'prototype.js').read_text() + theme[last:]
    return theme.replace('</style>', (FIXTURES / 'prototype.css').read_text() + '\n</style>', 1)

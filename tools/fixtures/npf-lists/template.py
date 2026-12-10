"""Restore exact native NPF list nesting once, before prose preparation."""
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent
ADOPTION_MARKER = 'Adopted native NPF list hierarchy.'
SOURCE = '{block:Text}{block:NotReblog}<template class="npf-list-source" data-npf="{URLEncodedNPF}"></template>{/block:NotReblog}{/block:Text}'


def transform(theme: str, source_root: Path | None = None) -> str:
    if ADOPTION_MARKER in theme:
        return theme
    if '<template class="npf-list-source"' not in theme:
        anchor = '      <div class="post-layout">'
        if theme.count(anchor) != 1:
            raise ValueError('Original text source template boundary changed')
        theme = theme.replace(anchor, '        ' + SOURCE + '\n' + anchor, 1)
    anchor = '  const preparedReblogContainers = new WeakSet();'
    if theme.count(anchor) != 1:
        raise ValueError('NPF list restoration must precede prose preparation')
    return theme.replace(anchor, '  // ' + ADOPTION_MARKER + '\n' + (FIXTURES/'restore.js').read_text() + anchor, 1)

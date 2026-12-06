"""Apply the accepted poll layout once, without preview-only mode switches."""
from pathlib import Path
import importlib.util

ADOPTION_MARKER = 'Adopted poll typography.'


def transform(theme: str, source_root: Path) -> str:
    if ADOPTION_MARKER in theme:
        return theme
    path = source_root / 'tools/fixtures/poll-side/template.py'
    spec = importlib.util.spec_from_file_location('nagame_adopted_poll_side', path)
    if spec is None or spec.loader is None:
        raise ImportError('Cannot load the accepted poll layout: ' + str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    adopted = module.transform(theme, 'side', source_root)
    # The retained image/poll path must also work outside a comparison page.
    # It still verifies real width, height and fragmentation before moving a poll.
    guard = """    if (document.body.dataset.pollMode !== 'auto') {
      poll.dataset.reason = 'comparison-independent';
      return false;
    }
"""
    if adopted.count(guard) != 1:
        raise ValueError('The preview-only poll mode boundary changed')
    adopted = adopted.replace(guard, '', 1)
    # Image placement can retain an earlier text run across a gallery. Polls
    # nevertheless use their immediate original neighbours, as the row path does.
    capture = "    if (parts.some(part => part.kind === 'gallery' || part.kind === 'poll')) figureGroups.push({ container, parts });"
    neighbours = """    parts.forEach((part, index) => {
      if (part.kind !== 'poll') return;
      const body = candidate => candidate?.kind === 'text' &&
        !candidate.flow.classList.contains('read-more-flow') &&
        candidate.nodes.some(node => node.textContent.trim());
      part.noBodyNeighbours = !body(parts[index - 1]) && !body(parts[index + 1]);
    });
"""
    if adopted.count(capture) != 1:
        raise ValueError('The poll neighbour capture boundary changed')
    adopted = adopted.replace(capture, neighbours + capture, 1)
    reset = '    delete poll.dataset.naturalHeight;\n'
    if adopted.count(reset) != 1:
        raise ValueError('The poll fallback state boundary changed')
    adopted = adopted.replace(reset, reset + """    if (part.noBodyNeighbours) {
      poll.dataset.reason = 'no-body-neighbours';
      return false;
    }
""", 1)
    if 'dataset.pollMode' in adopted:
        raise ValueError('The production poll layout still depends on a preview mode')
    return adopted.replace('</style>', '/* ' + ADOPTION_MARKER + ' */\n</style>', 1)

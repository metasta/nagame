"""Add local-only speaker cues to the accepted continuous theme."""

from pathlib import Path


FIXTURES = Path(__file__).resolve().parent
MARKER = "Local speaker identity prototype v2."
ANSWER_MARKER = "Native answer commentary speaker prototype."

REBLOG = '<path d="M3 5h9l-2.5-2.5M12 5l-2.5 2.5M13 11H4l2.5 2.5M4 11l2.5-2.5M3 5v3M13 11V8"/>'


def svg(path: str, class_name: str = "") -> str:
    return ('<svg class="' + class_name + '" viewBox="0 0 16 16" '
            'aria-hidden="true" focusable="false">' + path + '</svg>')


def symbol(kind: str, original: bool = True) -> str:
    if kind != 'reblog':
        return ''
    # Read original status once on the outer section; JavaScript decorates this span.
    return ('<span class="speaker-symbol speaker-symbol-reblog" aria-hidden="true">'
            + svg(REBLOG, 'speaker-reblog') + '</span>')


def avatar(variable: str = '', owner: bool = False) -> str:
    return ('<span class="speaker-avatar' + (' speaker-owner-avatar' if owner else '')
            + '" aria-hidden="true"' + ((' data-avatar="{' + variable + '}"') if variable else '')
            + '></span>')


BOOTSTRAP = '''
  // Read owner identity outside Posts, where Name cannot be a Link post title.
  const speakerOwner = document.querySelector('template.speaker-owner-source');
  function prepareSpeakerIdentity(scope) {
    scope.querySelectorAll('.speaker-owner-person:not(.speaker-unattributed)').forEach(person => {
      const name = person.querySelector('.speaker-owner-name');
      const portrait = person.querySelector('.speaker-owner-avatar');
      if (name) name.textContent = speakerOwner?.dataset.name || '';
      if (portrait) portrait.dataset.avatar = speakerOwner?.dataset.avatar || '';
    });
    // CSS backgrounds never enter the theme's media or caption classification.
    scope.querySelectorAll('.speaker-avatar[data-avatar]').forEach(portrait => {
      const value = portrait.dataset.avatar.trim();
      if (!value) return;
      try {
        const url = new URL(value, document.baseURI);
        if (!['https:', 'http:', 'file:', 'data:'].includes(url.protocol)) return;
        portrait.style.setProperty('--speaker-avatar-image', 'url(' + JSON.stringify(url.href) + ')');
      } catch (error) { /* The neutral portrait remains when the source is absent. */ }
    });
  }
  prepareSpeakerIdentity(document);
'''

ANSWER_FALLBACK = '''
  // Native answer trails contain commentary; Answer above remains independent.
  // Move the original Replies only when no native commentary body is available.
  document.querySelectorAll('.answer-native-trail').forEach(trail => {
    const native = [...trail.querySelectorAll(':scope > .reblog-entry > .reblog-body')];
    if (native.some(reblogHasContent)) return;
    const source = trail.nextElementSibling;
    if (!source?.matches('template.answer-native-fallback-source') || source.dataset.activated === 'true') return;
    trail.before(source.content);
    source.dataset.activated = 'true';
    trail.remove();
    prepareSpeakerIdentity(source.parentElement);
  });
'''

ANSWER_STREAM = '''
  // Continue original Answer and native commentary in the same outer text run.
  // Media-first contributions already retain their credited-media wrapper.
  document.querySelectorAll('.answer-native-trail.reblog-stream').forEach(trail => {
    if (!trail.hidden) trail.replaceWith(...trail.childNodes);
  });
'''


def answer_trail() -> str:
    """The official Answer example emits original Answer before Reblogs."""
    return ('<div class="reblog-trail answer-native-trail">\n'
        '{block:Reblogs}<section class="reblog-entry{block:isOriginalEntry} is-original{/block:isOriginalEntry}">\n'
        '<p class="reblog-author speaker-person">' + avatar('PortraitURL-64')
        + symbol('reblog', original=False)
        + '<span class="reblog-role speaker-role-semantic">投稿</span><span class="reblog-name">{Username}</span>'
        '{block:IsActive}{block:HasPermalink}<a class="reblog-author-link" href="{Permalink}" '
        'aria-label="{Username}の回答への追記"></a>{/block:HasPermalink}{/block:IsActive}'
        '{block:IsDeactivated}<span class="reblog-state">退会済み</span>{/block:IsDeactivated}</p>\n'
        '<div class="reblog-body">{Body}</div>\n'
        '</section>{/block:Reblogs}\n</div>')


def replace_once(theme: str, old: str, new: str) -> str:
    if theme.count(old) != 1:
        raise ValueError('Speaker prototype boundary changed: ' + old[:100])
    return theme.replace(old, new, 1)


def transform(theme: str) -> str:
    """Keep original role/name/link nodes and add decorative identity cues."""
    if MARKER in theme:
        if ANSWER_MARKER not in theme:
            raise ValueError('Regenerate from the untransformed accepted theme, not the previous speaker prototype')
        return theme
    if 'Adopted continuous reblog typography.' not in theme:
        raise ValueError('Use the currently accepted continuous-reblog theme')

    asker = '<p class="answer-person"><span class="answer-role">質問</span><span class="answer-name">{Asker}</span></p>'
    theme = replace_once(theme, asker,
        '<p class="answer-person speaker-person speaker-question">'
        + avatar('AskerPortraitURL-64')
        + '<span class="answer-name">{Asker}</span>'
        '<span class="answer-role speaker-answer-suffix">からの質問</span></p>')

    answerer = '<p class="answer-person"><span class="answer-role">元の回答</span><span class="answer-name">{Answerer}</span></p>'
    theme = replace_once(theme, answerer,
        '<p class="answer-person speaker-person speaker-answer">'
        + avatar('AnswererPortraitURL-64')
        + '<span class="answer-name">{Answerer}</span>'
        '<span class="answer-role speaker-answer-suffix">の回答</span></p>')

    replies = '<p class="answer-person"><span class="answer-role">回答{block:Answerer}への追記{/block:Answerer}</span></p>'
    reply_person = ('<p class="answer-person speaker-person speaker-answer speaker-owner-person'
        '{block:Answerer} speaker-unattributed{/block:Answerer}">'
        + avatar(owner=True)
        + '{block:Answerer}' + symbol('reblog', original=False) + '{/block:Answerer}'
        + '<span class="answer-name speaker-owner-name"></span>'
        '<span class="answer-role speaker-answer-suffix">の回答</span>'
        '{block:Answerer}<span class="speaker-role-semantic">回答への追記</span>{/block:Answerer}</p>')
    theme = replace_once(theme, replies, reply_person)

    reply_block = ('            <div class="answer-block answer-replies">\n'
        '              ' + reply_person + '\n'
        '              {Replies}\n'
        '            </div>')
    theme = replace_once(theme, reply_block,
        '            {block:NotReblog}' + reply_block.lstrip() + '{/block:NotReblog}\n'
        '            {block:RebloggedFrom}' + answer_trail() + '\n'
        '<template class="answer-native-fallback-source">' + reply_block.lstrip()
        + '</template><noscript><style>.answer-native-trail{display:none}</style>'
        + reply_block.lstrip() + '</noscript>{/block:RebloggedFrom}')

    author = '<p class="reblog-author"><span class="reblog-role">'
    if theme.count(author) != 7:
        raise ValueError('Expected seven native Reblogs author templates')
    theme = theme.replace(author,
        '<p class="reblog-author speaker-person">' + avatar('PortraitURL-64')
        + symbol('reblog') + '<span class="reblog-role speaker-role-semantic">')

    role_line = r"    role.textContent = role.closest('.reblog-entry').classList.contains('is-original') ? '\u539f\u6295\u7a3f' : '\u8ffd\u8a18';"
    theme = replace_once(theme, role_line,
        r"""    const entry = role.closest('.reblog-entry');
    const answer = role.closest('.answer-native-trail');
    const original = entry.classList.contains('is-original');
    const symbol = entry.querySelector(':scope > .reblog-author > .speaker-symbol-reblog');
    symbol?.classList.toggle('is-original', original && !answer);
    role.textContent = answer ? '\u56de\u7b54\u3078\u306e\u8ffd\u8a18' : original ? '\u539f\u6295\u7a3f' : '\u8ffd\u8a18';""")
    theme = replace_once(theme,
        '  // The original legacy field stays inert unless native trail content is unavailable.',
        ANSWER_FALLBACK + '  // The original legacy field stays inert unless native trail content is unavailable.')
    theme = replace_once(theme,
        '  // Text-only nested trails retain their wrapper and indentation, but belong',
        ANSWER_STREAM + '  // Text-only nested trails retain their wrapper and indentation, but belong')

    theme = replace_once(theme, '  <main id="posts" tabindex="-1">',
        '<template class="speaker-owner-source" data-name="{Name}" data-avatar="{PortraitURL-64}"></template>\n'
        '  <main id="posts" tabindex="-1">')
    theme = replace_once(theme, "  'use strict';", "  'use strict';\n" + BOOTSTRAP)
    head, tail = theme.split('</head>', 1)
    return replace_once(head, '</style>', '/* ' + MARKER + ' */\n/* ' + ANSWER_MARKER + ' */\n'
        + (FIXTURES / 'prototype.css').read_text() + '\n</style>') + '</head>' + tail

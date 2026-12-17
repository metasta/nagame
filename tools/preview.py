#!/usr/bin/env python3
"""Render local fixtures through the actual Tumblr theme, using only stdlib.

This is deliberately a small theme previewer, not an implementation of Tumblr.
Unknown blocks are omitted and unknown variables become empty strings. No data is
fetched, and all sample prose and placeholder graphics are original fixtures.
"""

from __future__ import annotations

import argparse
import base64
from dataclasses import dataclass, field
from html import escape, unescape
from html.parser import HTMLParser
import json
import io
from pathlib import Path
import re
import wave
from urllib.parse import quote


ROOT = Path(__file__).resolve().parent.parent
BLOCK = re.compile(r"\{(/?)block:([A-Za-z0-9]+)(?:\s+[^{}\n]*)?\}")
VARIABLE = re.compile(
    r"\{([A-Z][A-Za-z0-9: _-]*(?:\s+[^{}\n]*)?|(?:color|select|text|lang|image|font):[^{}\n]+)\}"
)


FONT_LABELS = {
    "System": "明朝体：端末のフォント",
    "Seiji": "明朝体：青磁",
    "SystemGothic": "ゴシック体：端末のフォント",
    "SeijiGothic": "ゴシック体：青磁",
}
FONT_NAMES = {label: name for name, label in FONT_LABELS.items()}


class Raw(str):
    """Fixture HTML or a trusted theme setting, already suitable for insertion."""


BLOG_NAME = "nagame-theme"
TAG_ORIENTATION_SAMPLES = (
    "CSS3", "HTML5", "iPhone16", "Web2.0", "ISO 8601", "10kg", "3.5インチ", "50%",
    "大正3年", "昭和19年", "第12回", "2026年", "第123回",
)
# Relevant, unmodified rules captured from Tumblr's public NPF stylesheet on 2026-12-04 and 2026-12-05.
# This reproduces the external cascade locally; it is not a complete Tumblr runtime.
# https://assets.tumblr.com/client/prod/standalone/blog-network-npf/index.build.css?_v=95f5092e0d649ce1fa2920ae25a6c556
NPF_DEFAULT_CSS = '''
p.npf_quote{font-family:Georgia,Times,Times New Roman,serif;font-size:23px}
p.npf_quirky{font-family:Fairwater,serif;font-size:24px;line-height:1.3em}
p.npf_chat{font-family:Source Code Pro,monospace}
span.tmblr-alt-text-helper{display:block;box-sizing:border-box;width:min-content;padding:1px 4px;border-radius:4px;margin-top:4px;background-color:rgba(18,18,18,.7);color:#fff;cursor:pointer;font-weight:900;line-height:normal;opacity:.1}
figure:hover span.tmblr-alt-text-helper,figure:focus-within span.tmblr-alt-text-helper{opacity:1}
figure.tmblr-full span.tmblr-alt-text-helper{position:absolute;left:15px;bottom:20px}
div.npf-link-block{align-items:center;border:1px solid #d0d0d0;border-radius:6px;display:flex;justify-content:center;margin:15px 0;overflow:hidden}
div.npf-link-block>a{color:inherit;text-decoration:none;width:100%}
div.npf-link-block .title{font-size:25px;line-height:34px;max-height:136px;overflow:hidden;overflow-wrap:anywhere;text-overflow:ellipsis}
div.npf-link-block.no-poster .title{padding:16px 12px 0}
div.npf-link-block .poster{align-items:center;background-clip:content-box;background-position:50%;background-repeat:no-repeat;background-size:cover;border-bottom:1px solid #d0d0d0;display:flex;height:250px;justify-content:center;position:relative}
div.npf-link-block .poster:before{background:#000;content:"";display:block;height:100%;opacity:.4;position:absolute;width:100%}
div.npf-link-block .poster .title{color:#fff;font-weight:400;padding:16px 12px;position:absolute;text-align:center}
div.npf-link-block .bottom{color:inherit;line-height:24px;padding:8px 12px 16px}
div.npf-link-block .bottom .description{color:inherit;font-size:16px;line-height:24px;margin:0;max-height:48px;overflow:hidden;overflow-wrap:anywhere;text-overflow:ellipsis}
div.npf-link-block .bottom .site-name{color:inherit;font-size:12.5px;font-weight:400;line-height:18px;margin-top:10px;opacity:.65;text-transform:uppercase}
.post div.npf_row,.post-content div.npf_row,body div.npf_row{align-items:stretch;display:flex;margin-top:0;overflow:hidden}
.post div.npf_row figure.tmblr-full,.post-content div.npf_row figure.tmblr-full,body div.npf_row figure.tmblr-full{flex:1;justify-content:space-between;margin:0;overflow-y:hidden}
.post div.npf_row .npf_col,.post div.npf_row figure.tmblr-full,.post-content div.npf_row .npf_col,.post-content div.npf_row figure.tmblr-full,body div.npf_row .npf_col,body div.npf_row figure.tmblr-full{display:flex;flex-direction:column;padding-left:2px;padding-right:2px}
.post div.npf_row .npf_col:first-child,.post div.npf_row figure.tmblr-full:first-child,.post-content div.npf_row .npf_col:first-child,.post-content div.npf_row figure.tmblr-full:first-child,body div.npf_row .npf_col:first-child,body div.npf_row figure.tmblr-full:first-child{padding-left:0}
.post div.npf_row .npf_col:last-child,.post div.npf_row figure.tmblr-full:last-child,.post-content div.npf_row .npf_col:last-child,.post-content div.npf_row figure.tmblr-full:last-child,body div.npf_row .npf_col:last-child,body div.npf_row figure.tmblr-full:last-child{padding-right:0}
.post div.npf_row img,.post-content div.npf_row img,body div.npf_row img{height:auto}
.post div.npf_row .npf_col,.post-content div.npf_row .npf_col,body div.npf_row .npf_col{flex:1}
.post div.npf_row .npf_col figure,.post-content div.npf_row .npf_col figure,body div.npf_row .npf_col figure{margin:0;position:relative;text-align:left;width:100%}
.post div.npf_row .npf_col figure img,.post-content div.npf_row .npf_col figure img,body div.npf_row .npf_col figure img{height:100%;-o-object-fit:cover;object-fit:cover;width:100%}
.post a.post_media_photo_anchor,.post-content a.post_media_photo_anchor,body a.post_media_photo_anchor{cursor:pointer;flex:1;text-decoration:none}
.post .crt-video+div.npf_row,.post div.npf_row+.crt-video,.post div.npf_row+p,.post p+div.npf_row,.post-content .crt-video+div.npf_row,.post-content div.npf_row+.crt-video,.post-content div.npf_row+p,.post-content p+div.npf_row,body .crt-video+div.npf_row,body div.npf_row+.crt-video,body div.npf_row+p,body p+div.npf_row{margin-top:15px}
.post div.npf_row+div.npf_row,.post div.npf_row+figure.tmblr-full,.post-content div.npf_row+div.npf_row,.post-content div.npf_row+figure.tmblr-full,body div.npf_row+div.npf_row,body div.npf_row+figure.tmblr-full{margin-top:4px}
.poll-post .poll-question{font-size:27px;font-weight:500;margin-bottom:20px}
.poll-post a.poll-row{align-items:center;background-color:#00b8ff;border:0;border-radius:18px;box-sizing:border-box;color:#000;display:flex;font-size:16px;font-weight:700;justify-content:center;line-height:20px;margin:0 0 10px;min-height:38px;overflow-wrap:anywhere;padding:7px 15px;position:relative;text-decoration:none;width:100%}
.poll-post a.poll-row p{margin:0}
.tmblr-full>.audio-caption{display:flex;flex-direction:row}
.tmblr-full>.audio-caption .audio-details{align-items:flex-start;display:flex;flex:1 0 auto;flex-direction:column;justify-content:center;padding:0 20px}
.tmblr-full>.audio-caption .title{font-weight:700;line-height:1.5}
.tmblr-full>.audio-caption .album,.tmblr-full>.audio-caption .artist{font-size:.875em;line-height:1.5}
'''
PREVIEW_PAGES = {
    "index.html": "一覧・先頭（1/7）",
    "index-middle.html": "一覧・中間（4/7）",
    "index-last.html": "一覧・最終（7/7）",
    "index-single.html": "一覧・全1ページ",
    "empty.html": "空の検索結果",
    "permalink.html": "個別投稿・最新とリアクション",
    "permalink-middle.html": "個別投稿・中間",
    "permalink-oldest.html": "個別投稿・最古",
    "day.html": "日別・前後あり",
    "day-previous.html": "日別・翌日のみ",
    "day-next.html": "日別・前日のみ",
}
BLOG_DESCRIPTION = Raw(
    '<p>雨の日に、縦書きの文章を読む。長雨は、日本語の文章と画像を静かに眺めるためのテーマです。'
    '短い記録から長い随筆まで、画面の広さに合わせて列を下へ送ります。</p>'
    '<p>この説明文では、複数の段落、<ruby>紫陽花<rt>あじさい</rt></ruby>のルビ、'
    '<a href="https://github.com/metasta/nagame">開発記録へのリンク</a>も確かめます。'
    '本文だけでなく、このブログの紹介も縦書きで読み進められることを確認してください。'
    '画像の短い説明と長い説明、投稿に添えた長いタグ、引用とリンクの位置も見比べます。</p>'
)


@dataclass
class Section:
    name: str
    children: list = field(default_factory=list)


def parse(template: str) -> list:
    root: list = []
    stack: list[tuple[str, list]] = [("", root)]
    position = 0
    for match in BLOCK.finditer(template):
        stack[-1][1].append(template[position:match.start()])
        closing, name = match.group(1), match.group(2)
        if closing:
            if len(stack) == 1 or stack[-1][0].casefold() != name.casefold():
                raise ValueError(f"Mismatched Tumblr block at character {match.start()}: {name}")
            stack.pop()
        else:
            node = Section(name)
            stack[-1][1].append(node)
            stack.append((name, node.children))
        position = match.end()
    stack[-1][1].append(template[position:])
    if len(stack) != 1:
        raise ValueError(f"Unclosed Tumblr block: {stack[-1][0]}")
    return root


class MetaSettings(HTMLParser):
    def __init__(self):
        super().__init__()
        self.defaults: dict[str, Raw] = {}
        self.fonts: list[tuple[str, str]] = []

    def handle_starttag(self, tag, attrs):
        if tag != "meta":
            return
        attrs = dict(attrs)
        name, value = attrs.get("name", ""), attrs.get("content", "")
        if name.startswith(("select:", "color:", "text:", "font:", "image:", "if:")):
            self.defaults.setdefault(name, Raw(value))
            if name.casefold() == "select:font":
                title = attrs.get("title", "")
                self.fonts.append((FONT_NAMES.get(title, title), value))


def plain(value) -> str:
    return unescape(re.sub(r"<[^>]*>", "", str(value)))


def normalized(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.casefold())


def font_stacks(settings: MetaSettings) -> dict[str, str]:
    """Match exact internal names so Seiji never selects Seiji Gothic."""
    return {name: next(value for title, value in settings.fonts if title == name)
            for name in FONT_LABELS if any(title == name for title, _ in settings.fonts)}


def variable(token: str, context: dict) -> str:
    if token in context:
        value = context[token]
    elif token.startswith("lang:"):
        value = {
            "Archive": "アーカイブ", "Search": "検索", "Previous": "前へ",
            "Prev": "前へ", "Next": "次へ", "Newer": "新しい投稿", "Older": "古い投稿",
            "No posts found": "該当する投稿はありません。", "Source": "出典",
            "Permalink for this post": "この投稿を開く", "Permalink": "投稿を開く",
            "Previous post": "前の投稿", "Next post": "次の投稿",
            "Previous day": "前の日", "Next day": "次の日",
            "Search results for SearchQuery": "検索結果",
        }.get(token[5:], token[5:])
    elif token.startswith("Plaintext"):
        return escape(plain(context.get(token[9:], "")), quote=True)
    elif token.startswith("URLEncoded"):
        return quote(plain(context.get(token[10:], "")), safe="")
    elif token.startswith("JS"):
        return json.dumps(str(context.get(token[2:], "")), ensure_ascii=False)[1:-1]
    else:
        # Theme helpers such as {LikeButton size="18" color="black"}.
        name = token.split()[0]
        if name in ("LikeButton", "ReblogButton"):
            label = "いいね" if name == "LikeButton" else "リブログ"
            size_match = re.search(r'\bsize=["\']?([0-9]+)', token)
            size = int(size_match.group(1)) if size_match else 20
            if name == "LikeButton":
                liked = bool(context.get("_liked"))
                color = "#d2546a" if liked else "#222"
                document = (
                    '<!doctype html><html lang="ja"><meta charset="utf-8"><title>いいね</title>'
                    f'<style>html,body{{width:{size}px;height:{size}px;margin:0;overflow:hidden}}'
                    f'button{{display:grid;place-items:center;width:{size}px;height:{size}px;padding:0;'
                    f'border:0;background:transparent;color:{color};font:{size}px/1 system-ui,sans-serif}}</style>'
                    f'<button type="button" disabled aria-label="いいね" aria-pressed="{str(liked).lower()}">♥</button></html>'
                )
                classes = "like_button liked" if liked else "like_button"
                return (f'<div class="{classes}" data-blog-name="{BLOG_NAME}" style="width:{size}px;height:{size}px">'
                        f'<iframe title="{label}" aria-label="{label}" width="{size}" height="{size}" '
                        f'style="display:block;width:{size}px;height:{size}px;border:0" '
                        f'srcdoc="{escape(document, quote=True)}"></iframe></div>')
            url = escape(str(context.get("ReblogURL", "#preview-reblog")), quote=True)
            return (f'<a class="reblog_button" href="{url}" aria-label="{label}" title="{label}" '
                    f'style="display:block;width:{size}px;height:{size}px;color:#222;writing-mode:horizontal-tb">'
                    f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
                    'viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false">'
                    '<path d="M18 6H6V2L1 7l5 5V8h12V6ZM6 18h12v4l5-5-5-5v4H6v2Z"/></svg></a>')
        value = context.get(name, "")
    return str(value) if isinstance(value, Raw) else escape(str(value), quote=True)


def contexts_for(name: str, context: dict) -> list[dict]:
    key = name.casefold()
    collections = {
        "posts": "_posts", "tags": "_tags", "lines": "_lines",
        "photos": "_photos", "jumppagination": "_pages", "pages": "_custom_pages",
        "reblogs": "_reblogs",
    }
    if key in collections:
        return [
            {**context, **item, "_blocks": {**context.get("_blocks", {}), **item.get("_blocks", {})}}
            for item in context.get(collections[key], [])
        ]
    explicit = context.get("_blocks", {})
    if key in explicit:
        return [context] if explicit[key] else []
    types = {"text", "photo", "panorama", "photoset", "quote", "link", "chat", "audio", "video", "answer"}
    if key in types:
        if key != context.get("_type"):
            return []
        return [context]
    if key.startswith("if"):
        negate = key.startswith("ifnot")
        setting_name = name[5:] if negate else name[2:]
        found = next((v for k, v in context.items() if k.startswith("if:") and normalized(k[3:]) == normalized(setting_name)), "0")
        truth = str(found).casefold() in {"1", "true", "yes", "on"}
        return [context] if truth != negate else []
    if key == "hastags":
        return [context] if context.get("_tags") else []
    if key == "contentsource":
        return [context] if context.get("SourceURL") else []
    if key == "notecount":
        return [context] if context.get("NoteCount") else []
    # Title/Caption/Description/Date/etc. are predicates over their variable.
    matching = next((v for k, v in context.items() if k.casefold() == key), None)
    return [context] if matching else []


def render(nodes: list, context: dict) -> str:
    result = []
    for node in nodes:
        if isinstance(node, str):
            result.append(VARIABLE.sub(lambda match: variable(match.group(1), context), node))
        else:
            result.extend(render(node.children, child) for child in contexts_for(node.name, context))
    return "".join(result)


def graphic(color="#a7bab4", width=1200, height=720) -> str:
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><rect width="100%" height="100%" fill="{color}"/><path d="M0 {height * .75} L{width} {height * .25}" stroke="#f3f0e8" stroke-width="2"/><circle cx="{width * .67}" cy="{height * .44}" r="{height * .16}" fill="#f3f0e8" opacity=".55"/></svg>'
    return "data:image/svg+xml," + quote(svg, safe="")


def paragraph(text: str) -> str:
    return "<p>" + text + "</p>"


def npf_photo(url: str, width: int, height: int, alt: str) -> str:
    """Observed Tumblr NPF image DOM; intrinsic size lives on the anchor."""
    image_url, description = escape(url, quote=True), escape(alt, quote=True)
    return (
        '<figure class="tmblr-full"><a class="post_media_photo_anchor" '
        f'data-big-photo="{image_url}" data-big-photo-width="{width}" data-big-photo-height="{height}">'
        f'<img class="post_media_photo image" src="{image_url}" alt="{description}"></a>'
        '<span class="tmblr-alt-text-helper">ALT</span></figure>'
    )


def npf_row(*photos: str) -> str:
    return '<div class="npf_row">' + ''.join('<div class="npf_col">' + photo + '</div>' for photo in photos) + '</div>'


def local_audio() -> str:
    """A quarter-second of playable silence, with no remote media dependency."""
    output = io.BytesIO()
    with wave.open(output, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(8000)
        audio.writeframes(b"\0\0" * 2000)
    return "data:audio/wav;base64," + base64.b64encode(output.getvalue()).decode("ascii")


def video_frame(width: int, height: int, label: str) -> Raw:
    document = (
        '<!doctype html><html lang="ja"><meta charset="utf-8">'
        '<style>html,body{height:100%;margin:0}body{display:grid;place-items:center;'
        'background:#a7bab4;color:#20352f;font:20px/1.5 system-ui;text-align:center;'
        'box-shadow:inset 0 0 0 3px #718d83}p{padding:1rem}</style>'
        f'<p>{escape(label)}<br>{width} × {height}</p></html>'
    )
    return Raw(f'<iframe title="{escape(label, quote=True)}" width="{width}" height="{height}" srcdoc="{escape(document, quote=True)}"></iframe>')


def preview_controls(document: str, stacks: dict[str, str], font: str, ink_bleed: bool, current_page: str = "index.html") -> str:
    """Append local-only tools after the theme has run; never modify its source."""
    document = document.replace("</head>", '<style id="preview-tumblr-npf-defaults">' + NPF_DEFAULT_CSS + '</style></head>')
    configuration = json.dumps({"font": font, "inkBleed": ink_bleed, "stacks": stacks}, ensure_ascii=False).replace("</", "<\\/")
    controls = r'''
<!-- Local preview tools: this panel is not part of nagame-theme.html. -->
<style>
#nagame-preview-tools { position: fixed; z-index: 10000; right: .75rem; bottom: .75rem; width: 19rem; max-width: calc(100vw - 1.5rem); max-height: calc(100vh - 1.5rem); overflow: auto; padding: .55rem .75rem; border: 1px solid var(--rule); border-radius: .4rem; background: var(--paper); color: var(--ink); box-shadow: 0 2px 12px #0002; font: 13px/1.5 system-ui, sans-serif; writing-mode: horizontal-tb; text-align: left; text-shadow: none; }
#nagame-preview-tools:not([open]) { width: auto; }
#nagame-preview-tools summary { cursor: pointer; }
#nagame-preview-tools label { display: block; margin-top: .75rem; }
#nagame-preview-tools select { margin-left: .5rem; max-width: 10rem; font: inherit; }
#nagame-preview-tools input { vertical-align: middle; }
#nagame-preview-tools nav { margin-top: .75rem; }
#nagame-preview-tools nav ul { margin: .5rem 0 0; padding-left: 1.25rem; }
#nagame-preview-tools nav a[aria-current] { font-weight: 700; }
#preview-font-status { display: block; margin-top: .75rem; padding-top: .5rem; border-top: 1px solid var(--rule); white-space: pre-line; overflow-wrap: anywhere; font-size: 11px; }
body[data-preview-ink-bleed="off"] .site-title, body[data-preview-ink-bleed="off"] .typeset { text-shadow: none !important; }
body[data-preview-ink-bleed="on"] .site-title, body[data-preview-ink-bleed="on"] .typeset { text-shadow: var(--ink-bleed-shadow) !important; }
@media print { #nagame-preview-tools { display: none; } }
</style>
<details id="nagame-preview-tools">
  <summary>表示確認</summary>
  <label for="preview-font-select">本文のフォント
    <select id="preview-font-select">__FONT_OPTIONS__</select>
  </label>
  <label for="preview-ink-bleed"><input id="preview-ink-bleed" type="checkbox"> 文字のにじみ</label>
  <nav aria-label="開発用プレビューのページ"><details><summary>ページ送りの見本</summary><ul>__PREVIEW_PAGES__</ul></details></nav>
  <output id="preview-font-status" aria-live="polite">フォントを確認しています…</output>
</details>
<script>
(() => {
  'use strict';
  const configuration = __PREVIEW_CONFIG__;
  const tools = document.getElementById('nagame-preview-tools');
  const select = document.getElementById('preview-font-select');
  const bleed = document.getElementById('preview-ink-bleed');
  const output = document.getElementById('preview-font-status');
  select.value = configuration.font;
  bleed.checked = configuration.inkBleed;
  function updateFontStatus() {
    const faces = [];
    if (document.fonts) document.fonts.forEach(face => {
      faces.push({ family: face.family.replace(/^['"]|['"]$/g, ''), weight: face.weight, status: face.status });
    });
    const loaded = [...new Set(faces.filter(face => face.status === 'loaded').map(face => face.family))];
    const status = JSON.stringify(faces);
    [tools, output].forEach(element => {
      element.dataset.fontSelection = select.value;
      element.dataset.inkBleed = bleed.checked ? 'on' : 'off';
      element.dataset.fontStatus = status;
      element.dataset.loadedFamilies = JSON.stringify(loaded);
      element.dataset.fontLoading = document.fonts ? document.fonts.status : 'unsupported';
    });
    output.textContent = '選択: ' + select.selectedOptions[0].textContent + ' / にじみ: ' + (bleed.checked ? 'ON' : 'OFF') + '\n' +
      (faces.length ? faces.map(face => face.family + ' (' + face.weight + '): ' + face.status).join('\n') : 'Webフォントの状態を取得できません。');
  }
  function apply() {
    document.body.style.setProperty('--font-reading', configuration.stacks[select.value]);
    document.body.dataset.readingFont = configuration.stacks[select.value];
    document.body.dataset.previewFont = select.value;
    document.body.dataset.previewInkBleed = bleed.checked ? 'on' : 'off';
    updateFontStatus();
    requestAnimationFrame(() => {
      updateFontStatus();
      // A cached-font switch may not emit loadingdone; reuse the theme's resize hook.
      window.dispatchEvent(new Event('resize'));
    });
    if (document.fonts) document.fonts.ready.then(updateFontStatus);
  }
  select.addEventListener('change', apply);
  bleed.addEventListener('change', apply);
  if (document.fonts) {
    document.fonts.ready.then(updateFontStatus);
    document.fonts.addEventListener('loading', updateFontStatus);
    document.fonts.addEventListener('loadingdone', updateFontStatus);
    document.fonts.addEventListener('loadingerror', updateFontStatus);
  }
  apply();
})();
</script>
'''.replace("__PREVIEW_CONFIG__", configuration)
    links = []
    for filename, label in PREVIEW_PAGES.items():
        current = ' aria-current="page"' if filename == current_page else ""
        links.append(f'<li><a href="{filename}"{current}>{escape(label)}</a></li>')
    options = ''.join(f'<option value="{name}">{escape(FONT_LABELS[name])}</option>' for name in stacks)
    controls = controls.replace("__FONT_OPTIONS__", options)
    controls = controls.replace("__PREVIEW_PAGES__", "".join(links))
    return document.replace("</body>", controls + "</body>")


def fixtures() -> list[dict]:
    image = graphic()
    second_image = graphic("#c9bca8", 800, 1000)
    third_image = graphic("#b7c0d2", 900, 900)
    short = (
        '<p>雨の音が、夜の部屋を静かに満たしている。窓を少し開けると、庭の土の匂いがした。</p>'
        '<p><ruby>長雨<rt>ながめ</rt></ruby>の朝には、いつもよりゆっくり本を読む。'
        '第<span class="tcy">12</span>号の余白に、小さな記録を残した。</p>'
        '<p><span class="kyuji">青磁の例　国・学・体</span>。'
        '<span class="shinji">端末のフォントの例　国・学・体</span>。入力した文字は同じです。</p>'
    )
    long = "".join(paragraph(text) for text in [
        "棚から取り出した本には、薄い紙の栞が挟まっていた。いつ読みかけたのか、もう思い出せない。栞の位置から数行戻ると、その日の明るさが少しずつ記憶に戻ってきた。",
        "窓辺の机に本を置き、ページの端を押さえる。文字は右から左へ列を移し、行の終わりでまた上へ戻る。目の動きが落ち着いてくるにつれ、雨の音は遠くなった。",
        "読みやすさは、文字の大きさだけで決まるものではない。列と列の間隔、句読点の位置、余白の広さによって、同じ言葉の印象が変わる。今日はその違いを、急がずに確かめている。",
        "短い段落が終わるところには、次の話へ進むための小さな間がある。空白を広くしすぎれば文章が離れ、詰めすぎれば境目を見失う。紙の本を隣に置き、画面と何度か見比べた。",
        "やがて雨が弱まり、庭の葉が一枚ずつ見えるようになった。机の上の明るさも変わる。読んだ箇所に印をつけようとして、結局そのまま本を閉じた。あとでまた探す時間も、読書のうちなのだろう。",
    ] * 5)
    npf = (
        short + '<h2>写真のある記録</h2>'
        f'<figure class="tmblr-full"><img src="{image}" alt="青磁色の試験画像" width="1200" height="720"><figcaption>色面と余白の表示確認。</figcaption></figure>'
        '<p>写真のあとにも文章が続く。段をまたいだ後で、文章の途中が隠れないことを確かめる。</p>'
        + npf_row(npf_photo(second_image, 800, 1000, "縦長の薄茶色の試験画像"),
                  npf_photo(image, 1200, 720, "横長の青磁色の試験画像"))
        + '<p>複数の画像のあとに置いた、最後の段落。</p>'
    )
    lists = (
        '<p>組版に使う要素を順に確認する。</p>'
        '<ul><li>最初の項目。<ul><li>一段深い項目。</li></ul></li><li>次の項目。</li></ul>'
        '<ol><li>順番のある説明。</li><li>ルビを含む<ruby>項目<rt>こうもく</rt></ruby>。</li></ol>'
        '<blockquote><p>引用の段落にも、十分な余白を設ける。</p></blockquote>'
        '<pre><code>const rain = "静かな雨";\nconsole.log(rain);\nhttps://example.com/a/very/long/path/that/needs/to/wrap/or/scroll</code></pre>'
        '<p>英字の例：Tumblr theme、数字の例：2026、URLの例：'
        '<a href="https://example.com">https://example.com/a/very/long/unbroken/path</a>。</p>'
    )
    specs = [
        ("text", "雨を読む", {"Body": Raw(short), "_tags": [
            {"Tag": tag, "TagURL": "#tag-" + str(number)} for number, tag in enumerate([
                "長雨", "text", "202612031234567890", "stage2", *TAG_ORIENTATION_SAMPLES,
            ], 1)
        ]}),
        ("text", "窓辺の長い読書", {"Body": Raw(long), "_tags": [
            {"Tag": "長いメタデータの表示確認のために一つのタグへ雨の日の読書と日本語の縦書き組版について記したもの", "TagURL": "#long-tag"},
            {"Tag": "a-long-unbroken-metadata-tag-for-checking-vertical-labels-and-safe-wrapping", "TagURL": "#long-ascii-tag"},
            {"Tag": "旧字", "TagURL": "#kyuji"},
            *[{"Tag": tag, "TagURL": "#tag-" + str(number)} for number, tag in enumerate([
                "雨の日の読書", "日本語組版", "縦書き", "随筆", "写真とことば",
                "reading-notes", "typography", "long-form-writing",
            ], 1)],
        ]}),
        ("text", "箇条書きとコード", {"Body": Raw(lists)}),
        ("text", "新形式の画像と文章", {"Body": Raw(npf), "_blocks": {"npf": True}, "_fixture_case": "npf-native-mixed"}),
        ("photo", "", {"Caption": Raw('<p>一枚の写真。<a href="https://example.com">撮影のメモ</a>も添える。</p>')}),
        ("panorama", "", {"Caption": Raw('<p>横長の写真。</p>'), "PhotoURL-Panorama": graphic("#bbcbc2", 1800, 480)}),
        ("photoset", "", {"Caption": Raw('<p>二枚の写真を並べた記録。</p>')}),
        ("quote", "", {"Quote": Raw("雨の降る日は、本の余白まで静かに見える。"), "Source": Raw("長雨のための表示サンプル"), "Length": "short"}),
        ("link", "", {"Name": "長雨の開発記録", "URL": "https://github.com/metasta/nagame", "Host": "github.com", "Description": Raw('<p>縦書きテーマの実装を読むためのリンク。</p>')}),
        ("chat", "雨の対話", {"_lines": [
            {"Name": "甲", "Label": "甲:", "Line": " \n雨はまだ降っていますか。 \n", "UserNumber": "1"},
            {"Name": "乙", "Label": "乙：", "Line": "ええ、もう少し続きそうです。\u3000", "UserNumber": "2"},
            {"Name": "", "Label": "", "Line": " \t声の主は見えない。雨音だけが近くに聞こえる。\n ", "UserNumber": "3"},
            {"Name": "窓辺で本を読んでいた人", "Label": "窓辺で本を読んでいた人: \t", "Line": (
                "時刻は12:30。もう少し雨が弱まったら、駅前の本屋まで歩いていこうと思っている。"
                "ただ、読みかけの文章にも続きがあるから、まずはこの一節を読み終えてしまいたい。"
                "「急がなくてもいい」と言われると、窓の外の景色も少し違って見える。\u3000 \n"
            ), "UserNumber": "4"},
            {"Name": "丙", "Label": "丙: ", "Line": Raw(
                '<br> \n<ruby>雨<rt>あめ</rt></ruby>は、<em>静か</em>だ。<br>'
                '次は<a href="https://example.com/reading">読書の記録</a>を開こう。'
                '<span> \n\t\u3000</span><br> \n'
            ), "UserNumber": "5"},
            {"Name": "丁", "Label": "丁：", "Line": "\u3000「もう少し、ここで読んでいこう。」 \n", "UserNumber": "6"},
            {"Name": "空行", "Label": "空行: ", "Line": " \t\n\u3000", "UserNumber": "7"},
            {"Name": "図", "Label": "図:", "Line": Raw(
                ' \n<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16" role="img" aria-label="文字A">'
                '<text x="0" y="12"> A </text></svg><br> \n'
            ), "UserNumber": "8"},
        ]}),
        ("audio", "", {"Caption": Raw('<p>音声埋め込みの表示確認。音声データはありません。</p>'), "AudioEmbed-400": Raw('<audio controls aria-label="表示確認用の音声埋め込み"></audio>'), "AudioEmbed-640": Raw('<audio controls aria-label="表示確認用の音声埋め込み"></audio>'), "AudioEmbed": True, "_blocks": {"audioplayer": False}}),
        ("video", "", {"Caption": Raw('<p>動画プレーヤーの表示確認。動画データはありません。</p>'), "Video-700": Raw(f'<video controls width="700" height="394" poster="{image}" aria-label="表示確認用の動画プレーヤー"></video>')}),
        ("answer", "", {"Asker": Raw('<a href="https://example.com">読者</a>'), "Question": Raw('<p>小さな画面でも縦書きで読めますか。</p>'), "Replies": Raw('<p>画面に合わせて段の長さを調整します。文字を大きくした場合や、画面を横にした場合も確認します。</p>')}),
        ("answer", "", {"Asker": Raw('<a href="https://example.com">別の読者</a>'), "Question": Raw('<p>別の人の回答をリブログできますか。</p>'), "Answerer": Raw('<a href="https://example.com">回答者</a>'), "Answer": Raw('<p>この段落は、元の回答者が書いた文章です。</p>'), "Replies": Raw('<p>こちらは、回答を紹介する人が添えた文章です。</p>')}),
        ("text", "雨の日のリブログ", {"Body": Raw(""), "_blocks": {"notreblog": False, "rebloggedfrom": True}, "_reblogs": [
            {"Username": "rain-reader", "Permalink": "https://example.com/original", "Body": Raw('<p>雨の庭を眺めながら、短い文章を書き留める。これは元の投稿者の文章。</p>'), "_blocks": {"isactive": True, "isdeactivated": False, "haspermalink": True, "isoriginalentry": True}},
            {"Username": "quiet-reader-deactivated", "Permalink": "", "Body": Raw('<p>紹介された文章を読み、午後の雨を思い出した。これは紹介した人の文章。</p>'), "_blocks": {"isactive": False, "isdeactivated": True, "haspermalink": False, "isoriginalentry": False}},
        ]}),
        ("audio", "", {"Caption": Raw('<p>旧音声プレーヤーの表示確認。音声データはありません。</p>'), "AudioPlayer": Raw('<audio controls aria-label="表示確認用の旧音声プレーヤー"></audio>'), "_blocks": {"audioembed": False, "audioplayer": True}}),
        ("video", "", {"Caption": Raw('<p>横長の埋め込み動画。元の比率は16:9。</p>'), "Video-700": video_frame(640, 360, "横長動画 16:9")}),
        ("video", "", {"Caption": Raw('<p>縦長の埋め込み動画。Tumblrのコンテナ内でも、元の比率9:16と中央位置を保つ。</p>'), "Video-700": Raw('<div class="tumblr_video_container" style="width: 360px; height: 640px">' + video_frame(360, 640, "縦長動画 9:16") + '</div>')}),
        ("video", "", {"Caption": Raw('<p>埋め込み動画。元の比率は4:3。</p>'), "Video-700": video_frame(640, 480, "動画 4:3")}),
        ("text", "画像のある入れ子の引用", {"Body": Raw(
            '<p>引用を始める前の文章。続く枠の中に、縦書きの文章と横組の画像を配置する。</p>'
            '<div class="sample-outer-wrapper"><blockquote>'
            '<p>引用の最初の段落。庭の木の葉に残った雨粒を眺めている。画像よりも前に置かれた、この文章の縦組を確かめる。</p>'
            '<div class="sample-inner-wrapper">'
            f'<figure><img src="{image}" alt="引用内の青磁色の試験画像" width="1200" height="720"><figcaption>引用の途中に置いた図。</figcaption></figure>'
            '<p>内側のラッパーにある、画像のあとの段落。文字と画像の順序が維持される。</p>'
            '</div>'
            '<p>引用の最後の段落。内側の要素が終わったあとにも、縦書きで文章が続く。</p>'
            '</blockquote></div>'
            f'<p>引用のあとに戻る。小さな絵文字<img class="emoji" src="{image}" width="20" height="20" alt="雨">を含むこの段落も、縦書きのまま読む。</p>'
        )}),
    ]
    long_caption = Raw(''.join(paragraph(text) for text in [
        "長い画像説明の最初の段落。窓辺の景色を写したつもりで、この色面を眺める。画像の大きさと文章の長さは一致しないので、説明が画像より長くなる場合も読み進められるか確かめる。",
        "次の段落では、右から左へ移る文字の列と、写真の端との間隔を見る。文章が一段で収まらないときも、次の段が本文や投稿の情報と重ならないことを確認する。",
        "ここには撮影した日の記録や、あとから思い出したことを続けて書ける。長い説明を付けた場合にも、ページの横へはみ出さず、下へスクロールして最後まで読めるようにしたい。",
    ] * 3))
    three_photos = [
        (image, 1200, 720, "横長の青磁色の画像"),
        (second_image, 800, 1000, "縦長の薄茶色の画像"),
        (third_image, 900, 900, "正方形の青灰色の画像"),
    ]
    narrow_portraits = [
        (graphic("#a7bab4", 240, 1200), 240, 1200, "縦横比0.2の青磁色の画像"),
        (graphic("#c9bca8", 300, 1200), 300, 1200, "縦横比0.25の薄茶色の画像"),
        (graphic("#b7c0d2", 360, 1200), 360, 1200, "縦横比0.3の青灰色の画像"),
    ]
    specs.extend([
        ("photo", "", {"Caption": Raw('<p>短い画像説明。</p><p>二行目には<a href="https://example.com/caption">撮影のメモ</a>を添える。</p>'), "SourceURL": "https://example.com/source", "SourceTitle": "図版の出典", "_fixture_case": "photo-caption-short"}),
        ("photo", "", {"Caption": long_caption, "_fixture_case": "photo-caption-long"}),
    ])
    for layout in ("111", "12", "21", "3"):
        caption = long_caption if layout in {"21", "3"} else Raw('<p>フォトセットの配置 ' + layout + '。三枚の画像と、この短い説明を見比べる。</p>')
        specs.append(("photoset", "", {
            "Caption": caption, "PhotosetLayout": layout, "_photo_specs": narrow_portraits if layout == "3" else three_photos,
            "_fixture_case": "photoset-layout-" + layout,
        }))
    specs.extend([
        ("link", "", {"Name": "雨の日の短いリンク", "URL": "https://example.com/short-link", "Host": "example.com", "Description": Raw('<p>短いリンク説明。中央の位置を確かめる。</p>'), "_blocks": {"thumbnail": False}, "_fixture_case": "link-short"}),
        ("link", "", {"Name": "画像と長い説明のあるリンク", "URL": "https://example.com/long-link", "Host": "example.com", "Description": long_caption, "_fixture_case": "link-long"}),
        ("quote", "", {"Quote": Raw("雨の音を聞きながら、一冊の本を開く。短い言葉にも長い記憶が重なり、読み終えたあとにもう一度、最初の行へ戻りたくなる。窓の外では、朝から降り続いていた雨が少しずつ弱まっていた。"), "Source": Raw("中くらいの引用の配置確認"), "Length": "medium", "_fixture_case": "quote-medium"}),
        ("quote", "", {"Quote": long_caption, "Source": Raw("長い引用の配置確認"), "Length": "long", "_fixture_case": "quote-long"}),
        ("text", "", {"Body": Raw('<script class="tumblr_preview_marker___">void 0;</script>'), "_fixture_case": "preview-marker-only"}),
        ("photo", "", {"Caption": Raw(
            '<p>短い説明にも、別の画像を挟む場合がある。</p>'
            f'<figure><img src="{second_image}" width="800" height="1000" alt="キャプション内の縦長画像"><figcaption>説明に添えた図。</figcaption></figure>'
            '<p>画像のあとにも説明が続く。</p>'
        ), "_fixture_case": "photo-caption-media"}),
    ])
    # Native NPF blocks are text-post Body HTML, not legacy Audio/Link substitutes.
    # Shape and classes match the published demo; prose and local media are synthetic.
    poll_question = "次の雨の日に読むなら"
    poll_answers = ["茶の諸流", "茶室", "芸術鑑賞", "花"]
    poll_data = {
        "type": "poll", "client_id": "preview-poll", "question": poll_question,
        "answers": [{"client_id": "preview-answer-" + str(index), "answer_text": answer}
                    for index, answer in enumerate(poll_answers, 1)],
        "settings": {"multiple_choice": False, "close_status": "closed-after", "expire_after": 86400, "source": "tumblr"},
    }
    poll = (
        '<div class="poll-post" data-npf="' + escape(json.dumps(poll_data, ensure_ascii=False), quote=True) + '">'
        '<p class="poll-question">' + poll_question + '</p>'
        + ''.join('<a href="#preview-poll" rel="nofollow" class="poll-row"><p>' + answer + '</p></a>'
                  for answer in poll_answers) + '</div>'
        '<p>この見本の選択肢は表示確認用です。投票は送信されません。</p>'
    )

    def native_link(poster: bool) -> str:
        title = '<div class="title">雨の日の読書と、窓辺に置いた一冊の本についての長い記録</div>'
        if poster:
            title = '<div class="poster" style="background-image:url(' + image + ')">' + title + '</div>'
        return (
            '<div class="npf-link-block' + (' has-poster' if poster else ' no-poster') + '">'
            '<a target="_blank" href="https://example.com/reading">' + title
            + '<div class="bottom"><div class="description">本を読む場所と、文章を読み終えたあとに残る余白について記した、表示確認用のリンクカードです。</div>'
            '<div class="site-name">example.com</div></div></a></div>'
        )

    specs.extend([
        ("text", "", {"Body": Raw(
            '<p class="npf_quote">雨の音が遠くなる。</p>'
            '<p><small>作者名　</small><a href="#quote-source"><small>作品名</small></a><small>より</small></p>'
        ), "_blocks": {"npf": True}, "_fixture_case": "npf-quote-source"}),
        ("text", "", {"Body": Raw(
            '<p class="npf_quote">雨の音が遠くなる。</p><p>引用の次に本文が続きます。</p>'
        ), "_blocks": {"npf": True}, "_fixture_case": "npf-quote-prose"}),
        ("text", "", {"Body": Raw(poll), "_blocks": {"npf": True}, "_fixture_case": "npf-poll"}),
        ("text", "", {"Body": Raw(native_link(True) + '<p>カードのあとにも縦書きの文章が続く。</p>'),
                        "_blocks": {"npf": True}, "_fixture_case": "npf-link-poster"}),
        ("text", "", {"Body": Raw(native_link(False) + '<p>画像のないカードでも、同じ順序で本文を読む。</p>'),
                        "_blocks": {"npf": True}, "_fixture_case": "npf-link-plain"}),
        ("text", "短い無音の試聴", {"Body": Raw(
            '<figure class="tmblr-full"><figcaption class="audio-caption">'
            '<span class="tmblr-audio-meta audio-details"><span class="tmblr-audio-meta title">短い無音の試聴</span>'
            '<span class="tmblr-audio-meta artist"></span><span class="tmblr-audio-meta album"></span></span></figcaption>'
            '<audio controls="controls"><source src="' + local_audio() + '" type="audio/wav"></audio></figure>'
            '<p>この音声は四分の一秒の無音です。実際の録音を使用せず、標準プレイヤーの表示と読み込みを確認します。</p>'
            '<p>見出しだけの段が、プレイヤーの前に大きな空白を作らないことも確かめます。</p>'
        ), "_blocks": {"npf": True}, "_fixture_case": "npf-audio"}),
        ("text", "複数の画像列と文章", {"Body": Raw(
            '<p>隣り合う二つの画像行を、保存された順序で読む。</p>'
            + npf_row(npf_photo(second_image, 800, 1000, "第一行の縦長画像"),
                      npf_photo(image, 1200, 720, "第一行の横長画像"))
            + npf_row(npf_photo(third_image, 900, 900, "第二行の正方形画像"))
            + '<p>この段落で画像のまとまりを区切る。</p>'
            + npf_row(npf_photo(image, 1200, 720, "文章のあとの独立した画像行"))
            + '<p>最後の画像のあとにも、文章と出典のリンクが残る。<a href="https://example.com/npf-source">表示確認用の出典</a>。</p>'
        ), "_blocks": {"npf": True}, "_fixture_case": "npf-multiple-rows"}),
    ])
    posts = []
    reaction_counts = (0, 1, 16, 341, 999, 1000, 100000, 8000000)
    for index, (kind, title, values) in enumerate(specs, 1):
        # Keep every date valid when adding fixtures; the first post exercises the longest label.
        day = 31 if index == 1 else (index - 1) % 31 + 1
        if index == 1:
            reply_count = reblog_count = like_count = 100000
        elif index == 2:
            reply_count = reblog_count = like_count = 0
        else:
            position = (index - 3) % len(reaction_counts)
            reply_count, reblog_count, like_count = (
                reaction_counts[(position + offset) % len(reaction_counts)] for offset in (0, 2, 4)
            )
        note_count = reply_count + reblog_count + like_count
        post = {
            "_type": kind, "Title": title, "PostTitle": title, "Body": Raw(""),
            "Name": BLOG_NAME,
            "Caption": Raw(""), "Description": Raw(""), "PostID": str(index), "PhotosetLayout": "2",
            "PostType": kind, "PostSummary": title or f"{kind} の表示確認",
            "Permalink": f"#post-{index}", "RelativePermalink": f"#post-{index}", "ReblogURL": f"#reblog-{index}",
            "TagsAsClasses": "oldfont" if index == 2 else "newfont" if index == 3 else "",
            "Year": "2026", "MonthNumber": "12", "MonthNumberWithZero": "12",
            "DayOfMonth": str(day), "DayOfMonthWithZero": f"{day:02d}",
            "Timestamp": "1796256000", "TimeAgo": "数日前", "ISO8601": f"2026-12-{day:02d}T09:00:00+09:00",
            "NoteCount": str(note_count), "NoteCountWithLabel": f"{note_count:,}件のリアクション", "Target": Raw(""),
            "ReplyCount": str(reply_count), "ReblogCount": str(reblog_count), "LikeCount": str(like_count),
            "_liked": index == 3, "_fixture_count_stress": index == 1,
            "PhotoAlt": "青磁色と薄茶色の表示確認用の図形", "PhotoWidth-HighRes": "1200", "PhotoHeight-HighRes": "720",
            "PhotoWidth-1280": "1200", "PhotoHeight-1280": "720",
            "PhotoWidth-Highres": "1200", "PhotoHeight-Highres": "720",
            "_tags": [{"Tag": "長雨", "TagURL": "#tag-nagame"}, {"Tag": kind, "TagURL": f"#tag-{kind}"}],
            "_blocks": {"date": True, "notreblog": True, "rebloggedfrom": False, "notecount": True, "postnotes": False},
        }
        for size in (75, 100, 250, 400, 500, 540, 700, 1280):
            post[f"PhotoURL-{size}"] = image
        post.update({"PhotoURL-HighRes": image, "PhotoURL-Highres": image,
                     "Thumbnail-HighRes": image, "Thumbnail": image,
                     "LinkOpenTag": Raw(f'<a href="{image}">'), "LinkCloseTag": Raw('</a>')})
        photos = []
        photo_specs = values.pop("_photo_specs", [
            (image, 1200, 720, "青磁色の画像"),
            (second_image, 800, 1000, "薄茶色の画像"),
        ])
        for number, (url, width, height, alt) in enumerate(photo_specs, 1):
            photo = {
                "PhotoURL-HighRes": url, "PhotoURL-Highres": url, "PhotoAlt": alt,
                "PhotoWidth-HighRes": str(width), "PhotoHeight-HighRes": str(height),
                "PhotoWidth-Highres": str(width), "PhotoHeight-Highres": str(height),
                "PhotoWidth": str(width), "PhotoHeight": str(height), "PhotoNumber": str(number),
            }
            for size in (75, 100, 250, 400, 500, 540, 700, 1280):
                scaled_width = min(size, width)
                photo[f"PhotoURL-{size}"] = url
                photo[f"PhotoWidth-{size}"] = str(scaled_width)
                photo[f"PhotoHeight-{size}"] = str(round(height * scaled_width / width))
            photos.append(photo)
        post["_photos"] = photos
        gallery = Raw('<div class="preview-photoset" style="display:grid;grid-template-columns:1fr 1fr;gap:8px;width:100%">' + ''.join(f'<img src="{p["PhotoURL-HighRes"]}" alt="{p["PhotoAlt"]}" style="width:100%;height:auto">' for p in photos) + '</div>')
        for size in (250, 400, 500, 700):
            post[f"Photoset-{size}"] = gallery
        post["Photoset"] = gallery
        supplied_blocks = values.pop("_blocks", {})
        post.update(values)
        post["_blocks"].update(supplied_blocks)
        posts.append(post)
    return posts



def notes_fixture() -> Raw:
    """Native-like notes markup; reply prose and pagination are synthetic/local.

    Avatar/action/clear and original_post match the observed public PostNotes DOM.
    The reply case exercises documented answer_content, not a captured reply DOM.
    """
    avatar = graphic("#a7bab4", 64, 64)
    long_url = "https://example.com/notes/a-very-long-unbroken-url-for-checking-reaction-comments-and-small-screen-wrapping"

    def note(classes: str, name: str, action: str, comment: str = "") -> str:
        blog_url = "https://example.com/" + quote(name) + "/"
        post_url = blog_url + "post/123456789"
        return (
            f'<li class="note {classes}">'
            f'<a rel="nofollow" class="avatar_frame" target="_blank" href="{blog_url}" title="{escape(name, quote=True)}">'
            f'<img src="{avatar}" class="avatar " alt=""></a>'
            f'<span class="action" data-post-url="{post_url}">'
            f'<a rel="nofollow" class="tumblelog" href="{post_url}">{escape(name)}</a>{action}'
            '                     </span><div class="clear"></div>'
            f'{comment}</li>'
        )

    return Raw(
        '<ol class="notes"><!-- START NOTES -->'
        + note(
            "like tumblelog_reader without_commentary",
            "reader-with-an-unusually-long-name-for-checking-note-wrapping",
            'がこの投稿を「スキ!」と言っています。',
        )
        + note(
            "reblog tumblelog_reader without_commentary", "雨の日の読書記録と日本語組版を眺める読者",
            'が<a rel="nofollow" class="source_tumblelog" href="https://example.com/nagame-theme/">nagame-theme</a>からリブログしました。',
        )
        + note(
            "reblog tumblelog_reader with_commentary", "雨音の記録",
            'がリブログしました。',
            '<blockquote><p>文章と画像の余白を見比べながら読みました。短い感想にも、複数の段落を添えることがあります。</p>'
            '<p>二段落目にも<a href="https://example.com/notes/reading">読書の記録へのリンク</a>を残します。</p></blockquote>',
        )
        + '<!-- Synthetic reply: long prose, line breaks, and a URL exercise wrapping. -->'
        + note(
            "reply tumblelog_reader", "複数行のコメントを投稿した読者の長い表示名",
            'がコメントしました。',
            '<blockquote><span class="answer_content">縦書きの本文を読み終えたあとにも、リアクションは横書きで読み進めたいと思いました。'
            '<br>二行目には画像やキャプションの表示について記します。</span>'
            '<p>別の段落も残し、折り返しと行間を確認します。参照先は'
            f'<a href="{long_url}">{long_url}</a>です。</p></blockquote>',
        )
        + note(
            "reblog tumblelog_nagame_theme original_post without_commentary", "nagame-theme",
            'の投稿です。',
        )
        + '<!-- END NOTES -->'
        '<li class="more_notes_link_container"><a class="more_notes_link" href="#preview-more-notes" '
        'title="さらにリアクションを表示">さらにリアクションを表示</a></li></ol>'
    )


def page_fixtures(posts: list[dict] | None = None) -> dict[str, dict]:
    """Reuse the same post corpus for navigation edges; original endpoint IDs stay fixed."""
    posts = fixtures() if posts is None else posts
    flags = {
        "indexpage": True, "permalinkpage": False, "pagination": False,
        "permalinkpagination": False, "daypage": False, "daypagination": False,
        "searchpage": False, "nosearchresults": False, "postsummary": False,
    }
    listing_files = {1: "index.html", 4: "index-middle.html", 7: "index-last.html"}

    def page_url(number: int) -> str:
        return listing_files.get(number, f"#page-{number}")

    cases = {}
    for number, filename in listing_files.items():
        window_start = max(1, min(number - 2, 3))
        cases[filename] = {
            "_posts": posts if number == 1 else [posts[0]],
            "CurrentPage": str(number), "TotalPages": "7",
            "PreviousPage": page_url(number - 1) if number > 1 else "",
            "NextPage": page_url(number + 1) if number < 7 else "",
            "_blocks": {**flags, "pagination": True},
            "_pages": [
                {"PageNumber": str(candidate), "URL": page_url(candidate),
                 "_blocks": {"currentpage": candidate == number, "jumppage": candidate != number}}
                for candidate in range(window_start, window_start + 5)
            ],
        }
    cases["index-single.html"] = {
        "_posts": [posts[0]], "CurrentPage": "1", "TotalPages": "1",
        "PreviousPage": "", "NextPage": "", "_blocks": flags,
        "_pages": [{"PageNumber": "1", "_blocks": {"currentpage": True, "jumppage": False}}],
    }
    cases["empty.html"] = {
        "_posts": [], "_pages": [], "SearchQuery": "雨のあと",
        "_blocks": {**flags, "searchpage": True, "nosearchresults": True},
    }
    permalinks = [
        ("permalink.html", posts[0]),
        ("permalink-middle.html", posts[15]),
        ("permalink-oldest.html", posts[31]),
    ]
    for position, (filename, post) in enumerate(permalinks):
        show_notes = position == 0
        cases[filename] = {
            "_posts": [{**post, "_blocks": {**post["_blocks"], "postnotes": show_notes},
                        "PostNotes": notes_fixture() if show_notes else Raw("")}],
            "_pages": [], "PostSummary": post["PostSummary"],
            # Observed on Tumblr: PreviousPost is older, NextPost is newer.
            "PreviousPost": permalinks[position + 1][0] if position + 1 < len(permalinks) else "",
            "NextPost": permalinks[position - 1][0] if position > 0 else "",
            "_blocks": {**flags, "indexpage": False, "permalinkpage": True,
                        "permalinkpagination": True, "postsummary": True},
        }
    days = [("day-previous.html", 15), ("day.html", 16), ("day-next.html", 17)]
    for position, (filename, day) in enumerate(days):
        cases[filename] = {
            "_posts": [posts[day - 1]], "_pages": [],
            "Year": "2026", "Month": "12月", "MonthNumber": "12", "MonthNumberWithZero": "12",
            "DayOfMonth": str(day), "DayOfMonthWithZero": f"{day:02d}",
            "PreviousDayPage": days[position - 1][0] if position > 0 else "",
            "NextDayPage": days[position + 1][0] if position + 1 < len(days) else "",
            "_blocks": {**flags, "daypage": True, "daypagination": True},
        }
    # Day archives can also span several ordinary listing pages; preserve both navigations.
    cases["day.html"].update({
        "CurrentPage": "4", "TotalPages": "7", "PreviousPage": "#day-page-3", "NextPage": "#day-page-5",
        "_pages": [
            {"PageNumber": str(number), "URL": f"#day-page-{number}",
             "_blocks": {"currentpage": number == 4, "jumppage": number != 4}}
            for number in range(2, 7)
        ],
    })
    cases["day.html"]["_blocks"]["pagination"] = True
    return cases


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", choices=tuple(FONT_LABELS), default="System")
    parser.add_argument("--ink-bleed", action="store_true")
    parser.add_argument("--color-mode", choices=("auto", "light", "dark"), default="auto")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "preview")
    args = parser.parse_args()
    template = (ROOT / "nagame-theme.html").read_text(encoding="utf-8")
    nodes = parse(template)
    settings = MetaSettings()
    settings.feed(template)
    stacks = font_stacks(settings)
    if args.font not in stacks:
        parser.error("Font is not defined in this theme: " + args.font)
    context = dict(settings.defaults)
    context["select:Font"] = Raw(stacks[args.font])
    context["select:Color mode"] = Raw(args.color_mode)
    for key in list(context):
        if key.startswith("if:") and normalized(key[3:]) == "inkbleed":
            context[key] = "1" if args.ink_bleed else "0"
    context["if:InkBleed"] = "1" if args.ink_bleed else "0"
    context.update({
        "Title": "長雨", "Name": BLOG_NAME, "Description": BLOG_DESCRIPTION,
        "MetaDescription": "縦書き・縦スクロールのTumblrテーマ、長雨。",
        "Favicon": graphic(), "PortraitURL-96": graphic(width=96, height=96), "PortraitURL-128": graphic(width=128, height=128),
        "AvatarShape": "circle", "RSS": "#rss", "BlogURL": "./index.html", "BlogLanguage": "ja", "CopyrightYears": "2014–2026",
        "CustomCSS": Raw(""), "SearchQuery": "",
        "_blocks": {"showtitle": True, "showdescription": True, "showavatar": True, "indexpage": True,
                    "permalinkpage": False, "pagination": True, "searchpage": False, "nosearchresults": False,
                    "postsummary": False, "daypage": False, "tagpage": False, "haspages": False},
    })
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for filename, overrides in page_fixtures().items():
        output = args.output_dir / filename
        page_context = {**context, **overrides, "_blocks": {**context["_blocks"], **overrides["_blocks"]}}
        document = render(nodes, page_context)
        output.write_text(preview_controls(document, stacks, args.font, args.ink_bleed, filename), encoding="utf-8")
        print(output)


if __name__ == "__main__":
    main()

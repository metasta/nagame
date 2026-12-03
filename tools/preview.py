#!/usr/bin/env python3
"""Render local fixtures through the actual Tumblr theme, using only stdlib.

This is deliberately a small theme previewer, not an implementation of Tumblr.
Unknown blocks are omitted and unknown variables become empty strings. No data is
fetched, and all sample prose and placeholder graphics are original fixtures.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from html import escape, unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import quote


ROOT = Path(__file__).resolve().parent.parent
BLOCK = re.compile(r"\{(/?)block:([A-Za-z0-9]+)(?:\s+[^{}\n]*)?\}")
VARIABLE = re.compile(
    r"\{([A-Z][A-Za-z0-9: _-]*(?:\s+[^{}\n]*)?|(?:color|select|text|lang|image|font):[^{}\n]+)\}"
)


class Raw(str):
    """Fixture HTML or a trusted theme setting, already suitable for insertion."""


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
                self.fonts.append((attrs.get("title", ""), value))


def plain(value) -> str:
    return unescape(re.sub(r"<[^>]*>", "", str(value)))


def normalized(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.casefold())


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
            if name == "LikeButton":
                document = (
                    '<!doctype html><html lang="ja"><meta charset="utf-8"><title>いいね</title>'
                    '<style>html,body{width:20px;height:20px;margin:0;overflow:hidden}'
                    'button{display:grid;place-items:center;width:20px;height:20px;padding:0;'
                    'border:0;background:transparent;color:#222;font:20px/1 system-ui,sans-serif}</style>'
                    '<button type="button" disabled aria-label="いいね">♥</button></html>'
                )
                return (f'<iframe title="{label}" aria-label="{label}" width="20" height="20" '
                        f'style="display:block;width:20px;height:20px;border:0" srcdoc="{escape(document, quote=True)}"></iframe>')
            return (f'<button type="button" disabled aria-label="{label}" '
                    'style="display:grid;place-items:center;width:20px;height:20px;min-width:0;'
                    'padding:0;border:0;background:transparent;color:#222;'
                    'font:20px/1 system-ui,sans-serif;writing-mode:horizontal-tb">↻</button>')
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
        return [context] if key == context.get("_type") else []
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


def video_frame(width: int, height: int, label: str) -> Raw:
    document = (
        '<!doctype html><html lang="ja"><meta charset="utf-8">'
        '<style>html,body{height:100%;margin:0}body{display:grid;place-items:center;'
        'background:#a7bab4;color:#20352f;font:20px/1.5 system-ui;text-align:center;'
        'box-shadow:inset 0 0 0 3px #718d83}p{padding:1rem}</style>'
        f'<p>{escape(label)}<br>{width} × {height}</p></html>'
    )
    return Raw(f'<iframe title="{escape(label, quote=True)}" width="{width}" height="{height}" srcdoc="{escape(document, quote=True)}"></iframe>')


def preview_controls(document: str, stacks: dict[str, str], font: str, ink_bleed: bool) -> str:
    """Append local-only tools after the theme has run; never modify its source."""
    configuration = json.dumps({"font": font, "inkBleed": ink_bleed, "stacks": stacks}, ensure_ascii=False).replace("</", "<\\/")
    controls = r'''
<!-- Local preview tools: this panel is not part of nagame-theme.html. -->
<style>
#nagame-preview-tools { position: fixed; z-index: 10000; right: .75rem; bottom: .75rem; width: 19rem; max-width: calc(100vw - 1.5rem); max-height: calc(100vh - 1.5rem); overflow: auto; padding: .55rem .75rem; border: 1px solid #a9b2ae; border-radius: .4rem; background: #fff; color: #22332d; box-shadow: 0 2px 12px #0002; font: 13px/1.5 system-ui, sans-serif; writing-mode: horizontal-tb; text-align: left; text-shadow: none; }
#nagame-preview-tools:not([open]) { width: auto; }
#nagame-preview-tools summary { cursor: pointer; }
#nagame-preview-tools label { display: block; margin-top: .75rem; }
#nagame-preview-tools select { margin-left: .5rem; max-width: 10rem; font: inherit; }
#nagame-preview-tools input { vertical-align: middle; }
#preview-font-status { display: block; margin-top: .75rem; padding-top: .5rem; border-top: 1px solid #d7ddd9; white-space: pre-line; overflow-wrap: anywhere; font-size: 11px; }
body[data-preview-ink-bleed="off"] .site-title, body[data-preview-ink-bleed="off"] .typeset { text-shadow: none !important; }
body[data-preview-ink-bleed="on"] .site-title, body[data-preview-ink-bleed="on"] .typeset { text-shadow: 0 0 .06em currentColor !important; }
@media print { #nagame-preview-tools { display: none; } }
</style>
<details id="nagame-preview-tools">
  <summary>表示確認</summary>
  <label for="preview-font-select">Font
    <select id="preview-font-select"><option value="System">System</option><option value="Seiji">Seiji（青磁）</option><option value="Asebi2">Asebi2（馬酔木明朝）</option></select>
  </label>
  <label for="preview-ink-bleed"><input id="preview-ink-bleed" type="checkbox"> Ink bleed（文字のにじみ）</label>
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
    output.textContent = '選択: ' + select.value + ' / にじみ: ' + (bleed.checked ? 'ON' : 'OFF') + '\n' +
      (faces.length ? faces.map(face => face.family + ' (' + face.weight + '): ' + face.status).join('\n') : 'Webフォントの状態を取得できません。');
  }
  function apply() {
    document.body.style.setProperty('--font-reading', configuration.stacks[select.value]);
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
    return document.replace("</body>", controls + "</body>")


def fixtures() -> list[dict]:
    image = graphic()
    second_image = graphic("#c9bca8", 800, 1000)
    third_image = graphic("#b7c0d2", 900, 900)
    short = (
        '<p>雨の音が、夜の部屋を静かに満たしている。窓を少し開けると、庭の土の匂いがした。</p>'
        '<p><ruby>長雨<rt>ながめ</rt></ruby>の朝には、いつもよりゆっくり本を読む。'
        '第<span class="tcy">12</span>号の余白に、小さな記録を残した。</p>'
        '<p><span class="kyuji">旧字の指定：国・学・体</span>。'
        '<span class="shinji">新字の指定：国・学・体</span>。文字列そのものは書き換えない。</p>'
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
        '<div class="npf_row">'
        f'<figure class="tmblr-full"><img src="{second_image}" alt="薄茶色の試験画像" width="800" height="1000"></figure>'
        f'<figure class="tmblr-full"><img src="{image}" alt="青磁色の試験画像" width="1200" height="720"></figure>'
        '</div><p>複数の画像のあとに置いた、最後の段落。</p>'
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
        ("text", "雨を読む", {"Body": Raw(short)}),
        ("text", "窓辺の長い読書", {"Body": Raw(long), "_tags": [
            {"Tag": "長いメタデータの表示確認のために一つのタグへ雨の日の読書と日本語の縦書き組版について記したもの", "TagURL": "#long-tag"},
            {"Tag": "a-long-unbroken-metadata-tag-for-checking-vertical-labels-and-safe-wrapping", "TagURL": "#long-ascii-tag"},
            {"Tag": "旧字", "TagURL": "#kyuji"},
        ]}),
        ("text", "箇条書きとコード", {"Body": Raw(lists)}),
        ("text", "新形式の画像と文章", {"Body": Raw(npf), "_blocks": {"npf": True}}),
        ("photo", "", {"Caption": Raw('<p>一枚の写真。<a href="https://example.com">撮影のメモ</a>も添える。</p>')}),
        ("panorama", "", {"Caption": Raw('<p>横長の写真。</p>'), "PhotoURL-Panorama": graphic("#bbcbc2", 1800, 480)}),
        ("photoset", "", {"Caption": Raw('<p>二枚の写真を並べた記録。</p>')}),
        ("quote", "", {"Quote": Raw("雨の降る日は、本の余白まで静かに見える。"), "Source": Raw("長雨のための表示サンプル"), "Length": "short"}),
        ("link", "", {"Name": "長雨の開発記録", "URL": "https://github.com/metasta/nagame", "Host": "github.com", "Description": Raw('<p>縦書きテーマの実装を読むためのリンク。</p>')}),
        ("chat", "雨の対話", {"_lines": [{"Name": "甲", "Label": "甲：", "Line": "雨はまだ降っていますか。", "UserNumber": "1"}, {"Name": "乙", "Label": "乙：", "Line": "ええ、もう少し続きそうです。", "UserNumber": "2"}]}),
        ("audio", "", {"Caption": Raw('<p>音声埋め込みの表示確認。音声データはありません。</p>'), "AudioEmbed-400": Raw('<audio controls aria-label="表示確認用の音声埋め込み"></audio>'), "AudioEmbed-640": Raw('<audio controls aria-label="表示確認用の音声埋め込み"></audio>'), "AudioEmbed": True, "_blocks": {"audioplayer": False}}),
        ("video", "", {"Caption": Raw('<p>動画プレーヤーの表示確認。動画データはありません。</p>'), "Video-700": Raw(f'<video controls width="700" height="394" poster="{image}" aria-label="表示確認用の動画プレーヤー"></video>')}),
        ("answer", "", {"Asker": Raw('<a href="https://example.com">読者</a>'), "Question": Raw('<p>小さな画面でも縦書きで読めますか。</p>'), "Replies": Raw('<p>画面に合わせて段の長さを調整します。文字を大きくした場合や、画面を横にした場合も確認します。</p>')}),
        ("answer", "", {"Asker": Raw('<a href="https://example.com">別の読者</a>'), "Question": Raw('<p>別の人の回答をリブログできますか。</p>'), "Answerer": Raw('<a href="https://example.com">回答者</a>'), "Answer": Raw('<p>この段落は、元の回答者が書いた文章です。</p>'), "Replies": Raw('<p>こちらは、回答を紹介する人が添えた文章です。</p>')}),
        ("text", "雨の日のリブログ", {"Body": Raw(""), "_blocks": {"notreblog": False, "rebloggedfrom": True}, "_reblogs": [
            {"Username": "rain-reader", "Permalink": "https://example.com/original", "Body": Raw('<p>雨の庭を眺めながら、短い文章を書き留める。これは元の投稿者の文章。</p>'), "_blocks": {"isactive": True, "isdeactivated": False}},
            {"Username": "quiet-reader-deactivated", "Body": Raw('<p>紹介された文章を読み、午後の雨を思い出した。これは紹介した人の文章。</p>'), "_blocks": {"isactive": False, "isdeactivated": True}},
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
        ("photo", "", {"Caption": Raw('<p>短い画像説明。画像と文字の位置を見比べる。</p>'), "_fixture_case": "photo-caption-short"}),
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
    ])
    posts = []
    for index, (kind, title, values) in enumerate(specs, 1):
        post = {
            "_type": kind, "Title": title, "PostTitle": title, "Body": Raw(""),
            "Caption": Raw(""), "Description": Raw(""), "PostID": str(index), "PhotosetLayout": "2",
            "PostType": kind, "PostSummary": title or f"{kind} の表示確認",
            "Permalink": f"#post-{index}", "RelativePermalink": f"#post-{index}",
            "TagsAsClasses": "oldfont" if index == 2 else "newfont" if index == 3 else "",
            "Year": "2026", "MonthNumber": "12", "MonthNumberWithZero": "12",
            "DayOfMonth": str(index), "DayOfMonthWithZero": f"{index:02d}",
            "Timestamp": "1796256000", "TimeAgo": "数日前", "ISO8601": f"2026-12-{index:02d}T09:00:00+09:00",
            "NoteCount": "3", "NoteCountWithLabel": "3件のリアクション", "Target": Raw(""),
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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", choices=("System", "Seiji", "Asebi2"), default="System")
    parser.add_argument("--ink-bleed", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "preview")
    args = parser.parse_args()
    template = (ROOT / "nagame-theme.html").read_text(encoding="utf-8")
    nodes = parse(template)
    settings = MetaSettings()
    settings.feed(template)
    patterns = {"System": r"system|yumin|標準|端末", "Seiji": r"seiji|青磁", "Asebi2": r"asebi2|asebi 2|馬酔木"}
    stacks = {name: next((value for title, value in settings.fonts if re.search(pattern, f"{title} {value}", re.I)), name) for name, pattern in patterns.items()}
    context = dict(settings.defaults)
    context["select:Font"] = Raw(stacks[args.font])
    for key in list(context):
        if key.startswith("if:") and normalized(key[3:]) == "inkbleed":
            context[key] = "1" if args.ink_bleed else "0"
    context["if:InkBleed"] = "1" if args.ink_bleed else "0"
    context.update({
        "Title": "長雨", "Description": BLOG_DESCRIPTION,
        "MetaDescription": "縦書き・縦スクロールのTumblrテーマ、長雨。",
        "Favicon": graphic(), "PortraitURL-96": graphic(width=96, height=96), "PortraitURL-128": graphic(width=128, height=128),
        "AvatarShape": "circle", "RSS": "#rss", "BlogURL": "./index.html", "BlogLanguage": "ja", "CopyrightYears": "2014–2026",
        "CustomCSS": Raw(""), "SearchQuery": "", "CurrentPage": "1", "TotalPages": "3", "NextPage": "#page-2", "PreviousPage": "",
        "_blocks": {"showtitle": True, "showdescription": True, "showavatar": True, "indexpage": True,
                    "permalinkpage": False, "pagination": True, "searchpage": False, "nosearchresults": False,
                    "postsummary": False, "daypage": False, "tagpage": False, "haspages": False},
        "_pages": [{"PageNumber": "1", "_blocks": {"currentpage": True, "jumppage": False}},
                   {"PageNumber": "2", "URL": "#page-2", "_blocks": {"currentpage": False, "jumppage": True}},
                   {"PageNumber": "3", "URL": "#page-3", "_blocks": {"currentpage": False, "jumppage": True}}],
    })
    posts = fixtures()
    cases = {"index.html": {"_posts": posts}}
    cases["empty.html"] = {"_posts": [], "SearchQuery": "雨のあと", "_blocks": {**context["_blocks"], "pagination": False, "searchpage": True, "nosearchresults": True}}
    note_html = Raw('<ol class="notes"><li class="note like"><span class="action">読者が「いいね」しました。</span></li><li class="note reblog"><span class="action">読者がリブログしました。</span><blockquote>余白の記録。</blockquote></li></ol>')
    permalink_post = {**posts[0], "_blocks": {**posts[0]["_blocks"], "postnotes": True}, "PostNotes": note_html}
    cases["permalink.html"] = {"_posts": [permalink_post], "PostSummary": "雨を読む", "_blocks": {**context["_blocks"], "indexpage": False, "permalinkpage": True, "pagination": False, "postsummary": True}}
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for filename, overrides in cases.items():
        output = args.output_dir / filename
        document = render(nodes, {**context, **overrides})
        output.write_text(preview_controls(document, stacks, args.font, args.ink_bleed), encoding="utf-8")
        print(output)


if __name__ == "__main__":
    main()

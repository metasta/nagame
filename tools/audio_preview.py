#!/usr/bin/env python3
"""Build fixed Kojonotsuki audio fixtures with the Nagame template and NPF CSS.

When installed as tools/audio_preview.py, ROOT is the repository root. A scratch
copy can use --source-root. Only the verified MP3 is accepted; this is not a
general audio converter. No production files are modified.
"""
from __future__ import annotations

import argparse
import hashlib
from html import escape
from html.parser import HTMLParser
import json
import mimetypes
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parent.parent
BLOG = "https://nagame-theme.tumblr.com"
PERMALINK = BLOG + "/post/835051671995531264"
AUDIO_SHA256 = "3cf6574c12c6eaae308ddd6e004ae5d33a0304231e565d79872a89a2770307ba"
PAGES = {
    "index.html": ("公開投稿相当", "公開した「荒城の月」のNPF構造を模した見本です。曲名のみを入れ、artistとalbumは空欄のままにしています。"),
    "metadata.html": ("作者・アルバムあり", "artistとalbumは組版確認用の仮情報です。実際の演奏者・収録アルバムを示す情報ではありません。外部埋め込みのページを除き、音源は同じ「荒城の月」です。"),
    "long-metadata.html": ("長いメタデータ", "曲名・artist・albumは長い和文と区切りのない欧文を含む試験データです。実在する曲名・作者情報ではありません。"),
    "legacy-short.html": ("旧形式・短い説明", "旧AudioテンプレートのCaption経路です。説明文を短くし、音源の出典・ライセンスはページ下部へ記載しています。プレイヤーは同じMP3を再生するaudio要素で、旧Tumblrプレイヤー自体の再現ではありません。"),
    "legacy-long.html": ("旧形式・長い説明", "旧AudioテンプレートのCaptionに、歌詞とクレジットを含む長い説明文を入れています。プレイヤーは短い説明のページと同じです。"),
    "external.html": ("外部・SoundCloud", "実際のTumblr下書きで確認したSoundCloud埋め込みの構造です。外部プレイヤーは幅100%・高さ500px。音声やジャケットは同梱せず、SoundCloudから読み込みます。"),
}
UI_CSS = """
.audio-audit { margin: 0 auto 1rem; padding: 1rem 0 .75rem; border-bottom: 1px solid var(--rule); font: .8125rem/1.7 var(--font-ui); color: var(--muted); writing-mode: horizontal-tb; }
.audio-audit h2 { margin: 0 0 .5rem; color: var(--ink); font: 600 .875rem/1.6 var(--font-ui); }
.audio-audit nav { display: flex; flex-wrap: wrap; gap: .4rem; }
.audio-audit nav a { display: block; padding: .25rem .6rem; border: 1px solid var(--rule); border-radius: 3px; color: inherit; text-decoration: none; }
.audio-audit nav a[aria-current] { color: var(--ink); border-color: var(--ink); background: color-mix(in srgb, var(--ink) 6%, var(--paper)); }
.audio-audit p { margin: .5rem 0 0; }
.audio-audit-footer { padding-top: 1rem; border-top: 1px solid var(--rule); font: .75rem/1.8 var(--font-ui); color: var(--muted); writing-mode: horizontal-tb; }
.audio-audit-footer p { margin: .5rem 0; }
@media print { .audio-audit { display: none; } }
"""
LYRICS = """<p>春高樓の花の宴<br>
めぐる盃影さして<br>
千代の松が枝わけ出でし<br>
むかしの光いまいづこ。</p>"""
LYRICS_CREDIT = '<p>土井晩翠作詞、滝廉太郎作曲「荒城の月」。歌詞第一節は『天地有情』青空文庫版より（原文の表記を維持）。入力：門田裕志、校正：林幸雄。<a href="https://www.aozora.gr.jp/cards/001081/card42233.html">作品カード</a>／<a href="https://www.aozora.gr.jp/cards/001081/files/42233_38066.html#midashi4410">本文</a>。</p>'
AUDIO_CREDIT = '<p>音源：ContributorQ。日付：1997年9月13日（Commons記載）。<a href="https://commons.wikimedia.org/wiki/File:Kojonotsuki.ogg">Wikimedia Commons「Kojonotsuki.ogg」</a>、<a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>。Wikimedia Commons配信のMP3形式変換版を使用（内容の切除・編集なし）。</p>'
EXTERNAL_URL = 'https://soundcloud.com/asuka_koto/hanarokushow_full'
EXTERNAL_EMBED = 'https://w.soundcloud.com/player/?url=https%3A%2F%2Fsoundcloud.com%2Fasuka_koto%2Fhanarokushow_full&visual=true&liking=false&sharing=false&auto_play=false&show_comments=false&continuous_play=false&origin=tumblr'
EXTERNAL_CREDIT = '<p>「花緑青に足拍子」作曲・箏：明日佳。<a href="https://asukakoto.official.ec/">演奏者公式サイト</a>／<a href="' + EXTERNAL_URL + '">SoundCloudの音源ページ</a>。</p><p>All rights reserved。音声・ジャケットは取得・同梱していません。外部プレイヤーのみを埋め込んでいます。</p>'


class AudioPayload(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inside = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "textarea" and dict(attrs).get("id") == "audio":
            self.inside = True

    def handle_endtag(self, tag):
        if tag == "textarea":
            self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.parts.append(data)


def body_payload(path: Path | None) -> str:
    if path is None:
        return LYRICS + LYRICS_CREDIT + AUDIO_CREDIT
    parser = AudioPayload()
    parser.feed(path.read_text(encoding="utf-8"))
    body = ''.join(parser.parts).strip()
    if not body or '<p' not in body or 'creativecommons.org/licenses/by-sa/4.0/' not in body:
        raise ValueError("Payload must contain textarea#audio with the credited audio description")
    return body


def audio_element(url: str, mime: str) -> str:
    return '<audio controls="controls"><source src="' + escape(url, quote=True) + '" type="' + escape(mime, quote=True) + '"></audio>'


def native_body(player: str, description: str, title: str, artist: str = "", album: str = "") -> str:
    return (
        '<h2>荒城の月</h2><figure class="tmblr-full"><figcaption class="audio-caption">'
        '<span class="tmblr-audio-meta audio-details"><span class="tmblr-audio-meta title">' + escape(title) + '</span>'
        '<span class="tmblr-audio-meta artist">' + escape(artist) + '</span>'
        '<span class="tmblr-audio-meta album">' + escape(album) + '</span></span></figcaption>'
        + player + '</figure>' + description
    )


def external_body() -> str:
    data = {"type": "audio", "provider": "soundcloud", "url": EXTERNAL_URL,
            "title": "Koto - Hanarokushow ni Ashibyo-shi (FULL Ver.)/ 箏曲 KOTO", "artist": "Asuka_Koto"}
    return (
        '<h2>花緑青に足拍子</h2><figure data-npf="' + escape(json.dumps(data, ensure_ascii=False), quote=True) + '">'
        '<iframe src="' + escape(EXTERNAL_EMBED, quote=True) + '" frameborder="0" class="soundcloud_audio_player" width="100%" height="500"></iframe>'
        '</figure>' + EXTERNAL_CREDIT
    )


def build(source_root: Path, output: Path, audio_file: Path, payload_file: Path | None, *, template_override: str | None = None) -> None:
    if not audio_file.is_file():
        raise FileNotFoundError(audio_file)
    digest = hashlib.sha256(audio_file.read_bytes()).hexdigest()
    if digest != AUDIO_SHA256:
        raise ValueError(
            "This generator only accepts the verified Kojonotsuki MP3 fixture "
            "(SHA-256 " + AUDIO_SHA256 + "). Refusing a different file to avoid "
            "assigning ContributorQ / CC BY-SA 4.0 credits to unrelated audio."
        )
    source_root = source_root.resolve()
    sys.path.insert(0, str(source_root / "tools"))
    import preview
    from figure_flow_preview import DESCRIPTION

    template = template_override if template_override is not None else (source_root / "nagame-theme.html").read_text(encoding="utf-8")
    template = template.replace('https://metasta.github.io/back-in-type-continued/assets/fonts/AsebiMincho2-Light.woff2', 'assets/AsebiMincho2-Light.woff2')
    settings = preview.MetaSettings()
    settings.feed(template)
    context = dict(settings.defaults)
    context.update({
        "select:Font": preview.Raw(next(value for title, value in settings.fonts if title == "Asebi2")),
        "select:LineLength": "26rem", "if:InkBleed": "0", "if:Ink bleed": "0",
        "Title": "長雨", "Name": "nagame-theme", "Description": DESCRIPTION,
        "MetaDescription": "長雨：音声の曲名・作者情報・説明文を実テーマで確認するローカル見本。",
        "Favicon": "assets/avatar.svg", "PortraitURL-96": "assets/avatar.svg", "AvatarShape": "circle",
        "RSS": BLOG + "/rss", "BlogURL": "./index.html", "BlogLanguage": "ja", "CopyrightYears": "2014–2026",
        "CustomCSS": preview.Raw(""), "SearchQuery": "", "_pages": [],
        "PreviousPost": "", "NextPost": "", "PostSummary": "荒城の月",
        "_blocks": {"showtitle": True, "showdescription": True, "description": True, "showavatar": True,
                    "indexpage": False, "permalinkpage": True, "postsummary": True, "permalinkpagination": False},
    })
    output.mkdir(parents=True, exist_ok=True)
    assets = output / "assets"
    assets.mkdir(exist_ok=True)
    for asset in (source_root / "tools/fixtures/figure-flow/assets").iterdir():
        if asset.is_file() and (asset.name == "avatar.svg" or asset.suffix.lower() in {".woff2", ".txt", ".md", ".json"}):
            shutil.copy2(asset, assets / asset.name)
    shutil.copy2(audio_file, assets / audio_file.name)
    shutil.copy2(source_root / "LICENSE.txt", output / "LICENSE.txt")
    description = body_payload(payload_file)
    player = audio_element("assets/" + audio_file.name, mimetypes.guess_type(audio_file.name)[0] or "audio/mpeg")
    titles = {
        "index.html": ("荒城の月", "", ""),
        "metadata.html": ("荒城の月", "演奏者名（組版確認用の仮情報）", "アルバム名（組版確認用の仮情報）"),
        "long-metadata.html": (
            "組版試験用の仮曲名：雨の日の庭と夕暮れの記憶をたどりながら日本の唱歌を聴くための長い記録" * 2,
            "組版試験用の仮作者：VeryLongUnbrokenArtistNameForTestingNarrowAudioMetadataWithoutClipping" * 2,
            "組版試験用の仮アルバム：静かな雨の午後に聴く音の記録と演奏についての長い説明" * 2,
        ),
    }
    nodes = preview.parse(template)
    for filename, (label, explanation) in PAGES.items():
        legacy = filename.startswith("legacy-")
        external = filename == "external.html"
        post = dict(preview.fixtures()[0])
        post.update({
            "_type": "audio" if legacy else "text", "PostType": "audio" if legacy else "text",
            "Title": "", "PostTitle": "荒城の月", "PostSummary": "荒城の月", "TagsAsClasses": "",
            "PostID": "835051671995531264", "Permalink": PERMALINK, "RelativePermalink": PERMALINK,
            "Year": "2026", "MonthNumber": "12", "MonthNumberWithZero": "12", "DayOfMonth": "4", "DayOfMonthWithZero": "04",
            "ReplyCount": "0", "ReblogCount": "0", "LikeCount": "0", "NoteCount": "0", "NoteCountWithLabel": "0件のリアクション",
            "Body": preview.Raw(""), "Caption": preview.Raw(""),
            "_tags": [{"Tag": tag, "TagURL": BLOG + "/tagged/" + preview.quote(tag)} for tag in ("荒城の月", "音声", "長雨")],
            "_blocks": {"date": True, "notreblog": True, "rebloggedfrom": False, "postnotes": False, "npf": not legacy,
                        "audioembed": False, "audioplayer": legacy},
        })
        if external:
            post.update({"Body": preview.Raw(external_body()), "PostTitle": "花緑青に足拍子", "PostSummary": "花緑青に足拍子",
                         "PostID": "0", "Permalink": "external.html", "RelativePermalink": "external.html",
                         "_tags": [{"Tag": tag, "TagURL": BLOG + "/tagged/" + preview.quote(tag)} for tag in ("花緑青に足拍子", "箏", "音声", "長雨")]})
        elif legacy:
            post["AudioPlayer"] = preview.Raw(player)
            post["Caption"] = preview.Raw('<p>土井晩翠作詞・滝廉太郎作曲「荒城の月」。</p>' if filename == "legacy-short.html" else description)
        else:
            post["Body"] = preview.Raw(native_body(player, description, *titles[filename]))
        context["_posts"] = [post]
        context["PostSummary"] = post["PostSummary"]
        document = preview.render(nodes, context)
        document = document.replace('<body', '<body data-audio-audit="' + filename.removesuffix('.html') + '"', 1)
        document = document.replace('</head>', '<style id="tumblr-npf-defaults">' + preview.NPF_DEFAULT_CSS + '</style><style id="audio-audit-ui">' + UI_CSS + '</style></head>')
        links = ''.join('<a href="' + page + '"' + (' aria-current="page"' if page == filename else '') + '>' + escape(name) + '</a>' for page, (name, _) in PAGES.items())
        panel = '<aside class="audio-audit shell"><h2>音声投稿の表示確認：' + escape(label) + '</h2><nav aria-label="音声見本を選ぶ">' + links + '</nav><p>' + escape(explanation) + '</p><p>音声部分は実テーマとTumblr標準NPFのCSSのみで描画しています。この見本の生成では、公開テーマ・投稿は変更しません。いいね・リブログは操作見本です。</p></aside>'
        document = document.replace('<nav class="site-nav shell"', panel + '\n<nav class="site-nav shell"', 1)
        document = document.replace('href="/"', 'href="' + BLOG + '/"')
        document = document.replace('action="/search"', 'action="' + BLOG + '/search"')
        document = document.replace('href="/archive"', 'href="' + BLOG + '/archive"')
        document = re.sub(r'href="(/day/[^\"]*)"', lambda match: 'href="' + BLOG + match.group(1) + '"', document)
        footer = '<footer class="audio-audit-footer shell"><p>音源・素材の出典</p>' + (EXTERNAL_CREDIT if external else AUDIO_CREDIT + '<p>歌詞：土井晩翠『天地有情』青空文庫版。曲名・作者・アルバムの仮情報を除き、説明文は既存のデモ投稿用素材を使用しています。</p>') + '<p>書体とテーマのライセンスはREADME.txtとassets内に収録しています。</p></footer>'
        document = document.replace('</body>', footer + '</body>')
        (output / filename).write_text(document, encoding="utf-8")
        print(output / filename)
    credits_source = (source_root / "tools/fixtures/figure-auto/README.txt").read_text(encoding="utf-8")
    credits = "・アイコン" + credits_source.split("・アイコン", 1)[1].split("再生成（", 1)[0]
    readme = "長雨：音声投稿の表示確認\n\n6つのHTMLとassetsを一緒に保管してください。公開投稿相当、仮の作者情報、長い仮メタデータ、旧Audioの短文・長文Caption、外部SoundCloudプレイヤーを比較します。音声部分の専用CSSは追加していません。\n\n同梱音源\nContributorQ。日付：1997年9月13日（Commons記載）。Wikimedia Commons『Kojonotsuki.ogg』のMP3変換版、CC BY-SA 4.0。内容の切除・編集なし。\nhttps://commons.wikimedia.org/wiki/File:Kojonotsuki.ogg\nhttps://creativecommons.org/licenses/by-sa/4.0/\n\n外部音源（external.html）\n『花緑青に足拍子』作曲・箏：明日佳。SoundCloudのtitle：Koto - Hanarokushow ni Ashibyo-shi (FULL Ver.)/ 箏曲 KOTO、artist：Asuka_Koto。\nAll rights reserved。音声・ジャケットは取得・同梱せず、実際のTumblr下書きと同じiframeを埋め込んでいます。再生には外部通信が必要です。\nhttps://asukakoto.official.ec/\n" + EXTERNAL_URL + "\n\n歌詞\n土井晩翠『天地有情』「荒城の月」第一節。底本：『明治文學全集58 土井晩翠 薄田泣菫 蒲原有明集』筑摩書房、1967年。入力：門田裕志、校正：林幸雄。\nhttps://www.aozora.gr.jp/cards/001081/files/42233_38066.html\n\n書体・アイコン・テーマ\n" + credits
    (output / "README.txt").write_text(readme, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, default=ROOT)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--audio-file", type=Path, required=True,
                        help="Verified Kojonotsuki MP3 fixture only; SHA-256 is checked before output (not a general audio converter)")
    parser.add_argument("--payload-file", type=Path, help="Optional existing materials HTML containing textarea#audio")
    args = parser.parse_args()
    output = args.output_dir or args.source_root / "preview/audio"
    build(args.source_root, output, args.audio_file, args.payload_file)


if __name__ == "__main__":
    main()

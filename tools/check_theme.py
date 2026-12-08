#!/usr/bin/env python3
"""Check the Tumblr template and generated JavaScript without extra packages.

The Customizer has been observed to remove simple braced tokens even inside
JavaScript (including ${name}, regex quantifiers such as {4}, and the
Script= form of Unicode property escapes). Separately,
this project's inline scripts stay ASCII to avoid encoding-dependent transfers;
Unicode escapes are allowed. These checks do not replace Tumblr's template engine.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
import base64
import hashlib
import importlib.util
import io
import json
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import wave

from build_theme import render as build_theme

from preview import (
    BLOG_DESCRIPTION, BLOG_NAME, PREVIEW_PAGES, TAG_ORIENTATION_SAMPLES, Raw,
    fixtures, notes_fixture, page_fixtures, parse, plain, render,
)
from check_color_mode import check_color_mode


ROOT = Path(__file__).resolve().parent.parent
BRACED_TOKEN = re.compile(r"\{[A-Za-z0-9_]+\}")
TUMBLR_SCRIPT_PROPERTY = re.compile(r"\\[pP]\{Script=[^{}]+\}")
NON_ASCII = re.compile(r"[^\x00-\x7f]")
JAVASCRIPT_TYPES = {"", "module", "text/javascript", "application/javascript"}
REACTION_FIELDS = {"コメント": "ReplyCount", "リブログ": "ReblogCount", "いいね": "LikeCount"}


@dataclass
class InlineScript:
    text: str
    line: int
    column: int
    kind: str

    def position(self, offset: int) -> tuple[int, int]:
        before = self.text[:offset]
        line = self.line + before.count("\n")
        column = len(before.rsplit("\n", 1)[-1]) + 1
        if "\n" not in before:
            column += self.column
        return line, column


class Scripts(HTMLParser):
    """Read inline script bodies as HTML raw text, with source locations."""

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.items: list[InlineScript] = []
        self.current: InlineScript | None = None

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            line, column = self.getpos()
            opening = self.get_starttag_text()
            # The body begins after the opening tag, including multiline tags.
            line += opening.count("\n")
            column = len(opening.rsplit("\n", 1)[-1]) if "\n" in opening else column + len(opening)
            self.current = InlineScript("", line, column, dict(attrs).get("type", "").lower())

    def handle_data(self, data):
        if self.current is not None:
            self.current.text += data

    def handle_endtag(self, tag):
        if tag == "script" and self.current is not None:
            self.items.append(self.current)
            self.current = None


class MetadataInputs(HTMLParser):
    """Collect raw metadata and fallback links before JavaScript enhances them."""

    def __init__(self):
        super().__init__()
        self.counts: list[dict] = []
        self.reply_links: list[dict] = []
        self.like_blogs: list[str] = []
        self.blog_name: str | None = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get("class", "").split()
        if tag == "body":
            self.blog_name = attrs.get("data-blog-name")
        elif tag == "span" and "action-count" in classes:
            self.counts.append(attrs)
        elif tag == "a" and "action-reply" in classes:
            self.reply_links.append(attrs)
        elif tag == "div" and "like_button" in classes:
            self.like_blogs.append(attrs.get("data-blog-name", ""))


@dataclass
class FixtureElement:
    tag: str
    attrs: dict = field(default_factory=dict)
    children: list = field(default_factory=list)

    def find(self, tag: str = "", css_class: str = "") -> list["FixtureElement"]:
        found = []
        for child in self.children:
            if isinstance(child, FixtureElement):
                if (not tag or child.tag == tag) and (not css_class or css_class in child.attrs.get("class", "").split()):
                    found.append(child)
                found.extend(child.find(tag, css_class))
        return found

    def text(self) -> str:
        return ''.join(child.text() if isinstance(child, FixtureElement) else child for child in self.children)


class FixtureHTML(HTMLParser):
    """A small tree for checking native fixture structure and payloads, not CSS."""
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self, html: str):
        super().__init__()
        self.root = FixtureElement("")
        self.stack = [self.root]
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        element = FixtureElement(tag, dict(attrs))
        self.stack[-1].children.append(element)
        if tag not in self.VOID:
            self.stack.append(element)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        self.stack[-1].children.append(data)


class PaginationMarkup(HTMLParser):
    """Read semantic link slots, leaving final CSS positioning to browser checks."""

    def __init__(self):
        super().__init__()
        self.navs: list[dict] = []
        self.current: dict | None = None
        self.page: str | None = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get("class", "").split()
        if tag == "nav":
            if "pagination" in classes:
                self.current = {"classes": classes, "links": [], "numbers": []}
                self.navs.append(self.current)
            return
        if self.current is None:
            return
        if tag == "li" and "data-page" in attrs:
            self.page = attrs["data-page"]
        elif tag == "a" and any(value in classes for value in ("pagination-older", "pagination-newer")):
            self.current["links"].append(attrs)
        elif tag in ("a", "span") and "pagination-number" in classes:
            self.current["numbers"].append({**attrs, "page": self.page})

    def handle_endtag(self, tag):
        if tag == "nav":
            self.current = None
            self.page = None
        elif tag == "li":
            self.page = None


def inline_scripts(document: str) -> list[InlineScript]:
    parser = Scripts()
    parser.feed(document)
    parser.close()
    if parser.current is not None:
        raise ValueError("Unclosed script element")
    return parser.items


def source_issues(document: str, name: str) -> list[str]:
    """Check Tumblr brace tokens and the project's ASCII-only script policy."""
    issues = []
    for script in inline_scripts(document):
        for match in BRACED_TOKEN.finditer(script.text):
            line, column = script.position(match.start())
            issues.append(
                f"{name}:{line}:{column}: {match.group()} can be removed as a Tumblr variable; "
                "use concatenation or an unbraced regex instead"
            )
        for match in TUMBLR_SCRIPT_PROPERTY.finditer(script.text):
            line, column = script.position(match.start())
            issues.append(
                f"{name}:{line}:{column}: {match.group()} is stripped by Tumblr as a theme tag; "
                "avoid Script= Unicode properties in inline scripts and verify the replacement in Tumblr"
            )
        for match in re.finditer(r"\\[tn]", script.text):
            line, column = script.position(match.start())
            issues.append(
                f"{name}:{line}:{column}: {match.group()} is decoded by Tumblr's preview; "
                "use character codes for control whitespace in inline scripts"
            )
        reported_lines = set()
        for match in NON_ASCII.finditer(script.text):
            line, column = script.position(match.start())
            if line in reported_lines:
                continue
            reported_lines.add(line)
            issues.append(
                f"{name}:{line}:{column}: non-ASCII U+{ord(match.group()):04X} in inline script; "
                "use an ASCII Unicode escape to keep transfers encoding-independent"
            )
    return issues


def check_generated_javascript(node: str, directory: Path) -> list[str]:
    issues = []
    count = 0
    for page in sorted(directory.glob("*.html")):
        for number, script in enumerate(inline_scripts(page.read_text(encoding="utf-8")), 1):
            if not script.text.strip() or script.kind not in JAVASCRIPT_TYPES:
                continue
            command = [node, "--check"]
            if script.kind == "module":
                command.append("--input-type=module")
            result = subprocess.run(command, input=script.text, text=True, capture_output=True)
            count += 1
            if result.returncode:
                details = (result.stderr or result.stdout).strip()
                issues.append(f"{page.name}: inline script {number} failed node --check:\n{details}")
    if count == 0:
        issues.append("Generated previews contain no JavaScript to check")
    elif not issues:
        print(f"PASS: node --check ({count} inline scripts across generated previews)")
    return issues


def check_fixture_coverage() -> list[str]:
    """Check fixture data and loop expansion without asserting theme CSS classes."""
    issues = []
    posts = fixtures()
    ids = [post["PostID"] for post in posts]
    if len(posts) < 32 or len(set(ids)) != len(ids) or set(ids) != {str(number) for number in range(1, len(posts) + 1)}:
        issues.append("Fixture IDs must remain contiguous and unique, preserving original IDs 1 through 32")
    issues.extend(check_npf_fixtures(posts))
    photosets = [post for post in posts if post["_type"] == "photoset"]
    layouts = {post.get("PhotosetLayout") for post in photosets}
    required_layouts = {"111", "12", "21", "3"}
    if not required_layouts.issubset(layouts):
        issues.append("Missing PhotosetLayout fixtures: " + ", ".join(sorted(required_layouts - layouts)))
    sample = parse(
        '<photoset layout="{PhotosetLayout}">{block:Photos}'
        '<img src="{PhotoURL-1280}" width="{PhotoWidth-1280}" height="{PhotoHeight-1280}" alt="{PhotoAlt}">'
        '{/block:Photos}</photoset>'
    )
    has_low_ratio_row = False
    for post in photosets:
        layout = str(post.get("PhotosetLayout", ""))
        photos = post.get("_photos", [])
        if not layout or any(digit not in "123" for digit in layout) or sum(int(digit) for digit in layout) != len(photos):
            issues.append(f"Photoset fixture {post['PostID']}: layout {layout!r} does not match its image count")
        for number, photo in enumerate(photos, 1):
            dimensions = [str(photo.get(name, "")) for name in ("PhotoWidth-1280", "PhotoHeight-1280")]
            if any(not value.isdigit() or int(value) <= 0 for value in dimensions) or not photo.get("PhotoAlt"):
                issues.append(f"Photoset fixture {post['PostID']}, image {number}: missing dimensions or alt text")
        rendered = render(sample, post)
        if f'layout="{layout}"' not in rendered or rendered.count("<img ") != len(photos) or '=""' in rendered:
            issues.append(f"Photoset fixture {post['PostID']}: PhotosetLayout or Photos loop expansion failed")
        if layout and all(digit in "123" for digit in layout):
            offset = 0
            for count in map(int, layout):
                row = photos[offset:offset + count]
                offset += count
                try:
                    ratios = [float(photo["PhotoWidth-1280"]) / float(photo["PhotoHeight-1280"]) for photo in row]
                except (KeyError, TypeError, ValueError, ZeroDivisionError):
                    continue
                if count > 1 and len(row) == count and all(ratio > 0 for ratio in ratios) and sum(ratios) < 1:
                    has_low_ratio_row = True
    if not has_low_ratio_row:
        issues.append("Photoset fixtures need a multi-image row whose aspect ratios sum to less than 1")

    captions = [len(plain(post.get("Caption", ""))) for post in posts if post["_type"] in {"photo", "photoset", "audio", "video"} and post.get("Caption")]
    if not captions or min(captions) > 60 or max(captions) < 500:
        issues.append("Media fixtures need both a short caption and a caption longer than 500 characters")
    cases = {post.get("_fixture_case"): post for post in posts if post.get("_fixture_case")}
    short_caption = str(cases.get("photo-caption-short", {}).get("Caption", ""))
    if len(plain(short_caption)) > 120 or short_caption.count("<p>") < 2 or "<a " not in short_caption:
        issues.append("Short caption fixture needs multiple lines and a link within 120 code points")
    media_caption = str(cases.get("photo-caption-media", {}).get("Caption", ""))
    if not media_caption or len(plain(media_caption)) > 120 or "<figure>" not in media_caption or "<img " not in media_caption:
        issues.append("Need a short caption containing image media to exercise the complex-caption fallback")
    tags = [tag.get("Tag", "") for post in posts for tag in post.get("_tags", [])]
    if not any(len(tag) > 40 and not tag.isascii() for tag in tags) or not any(len(tag) > 40 and tag.isascii() for tag in tags):
        issues.append("Metadata fixtures need long Japanese and unbroken Latin tags")
    if max((len(post.get("_tags", [])) for post in posts), default=0) < 10:
        issues.append("Metadata fixtures need at least ten tags on one post")
    if not {"大正3年", "昭和19年", "202612031234567890", "stage2"}.issubset(set(tags)):
        issues.append("Tag fixtures need Japanese-era dates, a long digit run, and mixed Latin/digit text")
    if not set(TAG_ORIENTATION_SAMPLES).issubset(set(tags)):
        issues.append("Tag fixtures need Latin/digit words, a decimal and percentage, short counts, and a four-digit year")
    required_counts = {"0", "1", "16", "341", "999", "1000", "100000", "8000000"}
    for field in REACTION_FIELDS.values():
        counts = {str(post.get(field, "")) for post in posts}
        if not required_counts.issubset(counts):
            issues.append(f"Missing {field} fixtures: " + ", ".join(sorted(required_counts - counts, key=int)))
        if any(not count.isdigit() for count in counts):
            issues.append(f"Raw {field} fixture values must remain numeric, including compactly displayed counts")
    for post in posts:
        count = str(post.get("NoteCount", ""))
        label_count = re.match(r"\s*([0-9][0-9,]*)", str(post.get("NoteCountWithLabel", "")))
        if not count.isdigit() or not label_count or int(label_count.group(1).replace(",", "")) != int(count):
            issues.append(f"Post {post['PostID']}: readable reaction label must retain the full count")
        components = [str(post.get(field, "")) for field in REACTION_FIELDS.values()]
        if not count.isdigit() or any(not value.isdigit() for value in components) or int(count) != sum(int(value) for value in components):
            issues.append(f"Post {post['PostID']}: NoteCount must equal ReplyCount + ReblogCount + LikeCount")
        if not post.get("ReblogURL"):
            issues.append(f"Post {post['PostID']}: missing ReblogURL fixture")
        try:
            date.fromisoformat(f"{post['Year']}-{post['MonthNumberWithZero']}-{post['DayOfMonthWithZero']}")
        except (KeyError, TypeError, ValueError):
            issues.append(f"Post {post['PostID']}: invalid date fixture")
    if not any(post.get("MonthNumberWithZero") == "12" and post.get("DayOfMonthWithZero") == "31" for post in posts):
        issues.append("Need December 31 to exercise the longest Japanese month/day label")
    if not any(
        post.get("MonthNumberWithZero") == "12" and post.get("DayOfMonthWithZero") == "31"
        and all(str(post.get(field)) == "100000" for field in REACTION_FIELDS.values())
        for post in posts
    ):
        issues.append("Need all three counts at 100K with December 31 on the same post for colophon-height stress")
    if not any(post.get("SourceURL") and post.get("SourceTitle") for post in posts):
        issues.append("Need a content-source attribution fixture")
    description = str(BLOG_DESCRIPTION)
    if len(plain(description)) < 140 or description.count("<p>") < 2 or "<ruby>" not in description or "<a " not in description:
        issues.append("Blog description fixture needs multiple paragraphs, ruby, a link, and at least 140 characters")
    lengths = {post.get("Length") for post in posts if post["_type"] == "quote"}
    if not {"short", "medium", "long"}.issubset(lengths):
        issues.append("Quote fixtures need short, medium, and long variants")
    links = [post for post in posts if post["_type"] == "link"]
    link_sample = parse('{Name}/{block:Link}{Name}{/block:Link}')
    if any(not post.get("Name") or post["Name"] == BLOG_NAME or render(link_sample, post) != str(post["Name"]) + "/" + str(post["Name"]) for post in links):
        issues.append("Link fixtures must preserve the link title as Name throughout the post context")
    if not any(post.get("_blocks", {}).get("thumbnail") is False and len(plain(post.get("Description", ""))) < 60 for post in links):
        issues.append("Link fixtures need a short description without a thumbnail")
    if not any(len(plain(post.get("Description", ""))) > 500 for post in links):
        issues.append("Link fixtures need a long description")
    for size in (18, 20):
        like = render(parse(f'{{LikeButton size="{size}" color="black"}}'), {})
        reblog = render(parse(f'{{ReblogButton size="{size}" color="black"}}'), {"ReblogURL": "#reblog-test"})
        if not like.startswith('<div class="like_button"') or '<iframe ' not in like or f'width="{size}" height="{size}"' not in like or 'srcdoc="' not in like or ' src=' in like:
            issues.append(f"Like fixture must wrap its {size}px local iframe in div.like_button")
        if '<meta charset="utf-8">' not in unescape(like) or 'aria-label="いいね"' not in like or '♥' not in like:
            issues.append("Like iframe fixture needs UTF-8 content, an accessible label, and a heart icon")
        if f'data-blog-name="{BLOG_NAME}"' not in like:
            issues.append("Native like fixture must retain the blog name independently of the post Name variable")
        if not reblog.startswith('<a class="reblog_button"') or 'href="#reblog-test"' not in reblog or '<svg ' not in reblog or f'width="{size}" height="{size}"' not in reblog:
            issues.append(f"Reblog fixture must be a {size}px native-style anchor and SVG with the supplied ReblogURL")
    liked = next((post for post in posts if post.get("_liked")), None)
    if not liked or 'class="like_button liked"' not in render(parse('{LikeButton size="18"}'), liked):
        issues.append("Need one already-liked native-button fixture")
    actions = render(parse('<ul class="post-actions"><li>{ReblogButton}</li><li>{LikeButton}</li></ul>'), {})
    if '<iframe ' not in actions:
        issues.append("post-actions fixture must contain iframe media, matching Tumblr's LikeButton DOM")
    markers = [post for post in posts if post.get("_fixture_case") == "preview-marker-only"]
    if len(markers) != 1:
        issues.append("Need exactly one preview-marker-only fixture")
    else:
        marker = markers[0]
        body = str(marker.get("Body", ""))
        scripts = inline_scripts(body)
        if marker["_type"] != "text" or marker.get("Title") or len(scripts) != 1 or scripts[0].text.strip() != "void 0;" or 'class="tumblr_preview_marker___"' not in body:
            issues.append("Preview marker fixture must be titleless text with only Tumblr's marker script")
        if re.sub(r"<script\b[^>]*>.*?</script>", "", body, flags=re.S).strip():
            issues.append("Preview marker fixture must have no visible body content")
        if not marker.get("_tags") or not marker.get("NoteCount") or not marker.get("_blocks", {}).get("date"):
            issues.append("Preview marker fixture must retain normal post metadata")
    if not issues:
        print("PASS: fixture data (short multiline/long/media captions; Japanese/Latin/digit tags)")
        print(f"PASS: {len(posts)} post IDs (original 1–32 preserved); each reaction kind covers 0/1/16/341/999/1000/100000/8000000; NoteCount totals")
        print("PASS: longest date with all three counts at 100K, plus full total-count labels")
        print("PASS: blog description, content source, and quote/link variants")
        print("PASS: PhotosetLayout 111/12/21/3 image counts, dimensions, alt text, and Photos loop expansion")
        print("PASS: multi-image photoset row with aspect-ratio sum below 1")
        print("PASS: native-style like wrapper/iframe and reblog anchor/SVG respect 18px and 20px sizes")
        print("PASS: preview-marker-only fixture (no visible body; normal metadata)")
    return issues


def check_npf_fixtures(posts: list[dict]) -> list[str]:
    """Require native NPF DOM and usable inputs that exercise its real code paths."""
    issues = []
    cases = {post.get("_fixture_case"): post for post in posts}
    required = {"npf-native-mixed", "npf-poll", "npf-link-poster", "npf-link-plain", "npf-audio", "npf-multiple-rows"}
    if not required.issubset(cases):
        return ["Missing native NPF fixtures: " + ', '.join(sorted(required - cases.keys()))]
    trees = {case: FixtureHTML(str(cases[case].get("Body", ""))).root for case in required}
    if any(cases[case]["_type"] != "text" or not cases[case].get("_blocks", {}).get("npf") for case in required):
        issues.append("Native NPF samples must use text-post Body HTML, not legacy Audio/Link variables")
    mixed_ratios = []
    for row in trees["npf-native-mixed"].find("div", "npf_row"):
        columns = [child for child in row.children if isinstance(child, FixtureElement)]
        ratios = []
        for column in columns:
            photos = column.find("a", "post_media_photo_anchor")
            images = column.find("img", "post_media_photo")
            if column.tag != "div" or "npf_col" not in column.attrs.get("class", "").split() or len(photos) != 1 or len(images) != 1 or not column.find("figure", "tmblr-full") or not column.find("span", "tmblr-alt-text-helper"):
                issues.append("Native NPF row must retain npf_col > figure > photo anchor/image and ALT helper")
                continue
            anchor, image = photos[0], images[0]
            try:
                width = int(anchor.attrs["data-big-photo-width"])
                height = int(anchor.attrs["data-big-photo-height"])
                if width <= 0 or height <= 0:
                    raise ValueError
                ratios.append(width / height)
            except (KeyError, ValueError, ZeroDivisionError):
                issues.append("Native NPF photo anchors need positive intrinsic width/height metadata")
            if not anchor.attrs.get("data-big-photo") or not image.attrs.get("src") or not image.attrs.get("alt"):
                issues.append("Native NPF photo source, lightbox target, and alt text must be retained")
        mixed_ratios.extend(ratios if len(ratios) > 1 else [])
    if not any(ratio < 1 for ratio in mixed_ratios) or not any(ratio > 1 for ratio in mixed_ratios):
        issues.append("Native NPF mixed row must combine portrait and landscape images")
    sequence = [child for child in trees["npf-multiple-rows"].children if isinstance(child, FixtureElement)]
    if [child.tag for child in sequence] != ["p", "div", "div", "p", "div", "p"] or [len(row.find("div", "npf_col")) for row in trees["npf-multiple-rows"].find("div", "npf_row")] != [2, 1, 1]:
        issues.append("NPF multirow sample needs adjacent 2+1 image rows, a prose boundary, then an independent row")
    poll = trees["npf-poll"].find("div", "poll-post")
    try:
        data = json.loads(poll[0].attrs["data-npf"])
        choices = poll[0].find("a", "poll-row")
        questions = poll[0].find("p", "poll-question")
        if data["type"] != "poll" or len(choices) != 4 or len(questions) != 1 or questions[0].text() != data["question"] or [choice.text() for choice in choices] != [answer["answer_text"] for answer in data["answers"]] or any(not choice.attrs.get("href") or not choice.find("p") for choice in choices):
            raise ValueError
    except (IndexError, KeyError, TypeError, ValueError):
        issues.append("Native poll needs data-npf JSON, a matching question, and four linked paragraph choices")
    for case in ("npf-link-poster", "npf-link-plain"):
        cards = trees[case].find("div", "npf-link-block")
        if len(cards) != 1 or not cards[0].find("a") or not cards[0].find("div", "title") or not cards[0].find("div", "bottom") or not cards[0].find("div", "description") or not cards[0].find("div", "site-name"):
            issues.append(case + ": native link card must retain destination, title, description, and site name")
        if case == "npf-link-poster" and (not cards or not cards[0].find("div", "poster") or "background-image:url(" not in cards[0].find("div", "poster")[0].attrs.get("style", "")):
            issues.append("NPF poster link must use a background-image poster, not an img-dependent legacy card")
    audio_tree = trees["npf-audio"]
    players = audio_tree.find("audio")
    sources = audio_tree.find("source")
    if not cases["npf-audio"].get("Title") or len(players) != 1 or "controls" not in players[0].attrs or len(sources) != 1 or not audio_tree.find("figcaption", "audio-caption") or not all(audio_tree.find("span", name) for name in ("title", "artist", "album")):
        issues.append("Native audio needs a heading-only prefix, figure metadata, and audio > source with controls")
    try:
        payload = sources[0].attrs["src"].removeprefix("data:audio/wav;base64,")
        with wave.open(io.BytesIO(base64.b64decode(payload, validate=True)), "rb") as audio:
            if audio.getnframes() <= 0 or audio.getframerate() <= 0:
                raise ValueError
    except (IndexError, KeyError, ValueError, wave.Error, EOFError):
        issues.append("Native audio fixture source must be a valid local WAV with nonzero duration")
    if not issues:
        print("PASS: native NPF image rows, intrinsic metadata/ALT, prose boundaries, poll JSON/choices, poster/plain links, and playable local audio")
    return issues


def check_page_fixture_coverage() -> list[str]:
    """Cover navigation endpoints and verify that neighbor links match chronology."""
    cases = page_fixtures()
    issues = []
    if set(cases) != set(PREVIEW_PAGES):
        issues.append("Preview page cases and their local navigation menu do not match")
    listings = [case for case in cases.values() if case["_blocks"].get("pagination")]
    states = set()
    for case in listings:
        current = int(case["CurrentPage"])
        total = int(case["TotalPages"])
        numbers = [int(page["PageNumber"]) for page in case["_pages"]]
        if total < 5 or len(numbers) != 5 or len(set(numbers)) != 5 or current not in numbers:
            issues.append("Listing navigation fixtures must show exactly five distinct numbers, including the current page, within JumpPagination length=5")
        states.add("first" if current == 1 else "last" if current == total else "middle")
        if bool(case.get("PreviousPage")) != (current > 1) or bool(case.get("NextPage")) != (current < total):
            issues.append("Listing fixture's PreviousPage/NextPage availability does not match its page number")
    if states != {"first", "middle", "last"}:
        issues.append("Need first, middle, and last listing-page fixtures")
    single = cases.get("index-single.html", {})
    if single.get("TotalPages") != "1" or single.get("PreviousPage") or single.get("NextPage") or single.get("_blocks", {}).get("pagination"):
        issues.append("Single-page fixture must have no pagination links")
    for flag, previous, following, previous_is_newer in (
        ("permalinkpagination", "PreviousPost", "NextPost", False),
        ("daypagination", "PreviousDayPage", "NextDayPage", False),
    ):
        neighbors = [case for case in cases.values() if case["_blocks"].get(flag)]
        edges = {(bool(case.get(previous)), bool(case.get(following))) for case in neighbors}
        if not {(False, True), (True, True), (True, False)}.issubset(edges):
            issues.append(f"Need both endpoints and a middle fixture for {flag}")
        for case in neighbors:
            post = case["_posts"][0]
            current = date.fromisoformat(str(post["ISO8601"])[:10])
            for field, must_be_newer in ((previous, previous_is_newer), (following, not previous_is_newer)):
                target = case.get(field)
                if not target:
                    continue
                if target not in cases:
                    issues.append(f"Neighbor fixture {target!r} has no generated page")
                    continue
                target_date = date.fromisoformat(str(cases[target]["_posts"][0]["ISO8601"])[:10])
                valid_direction = target_date > current if must_be_newer else target_date < current
                if not valid_direction:
                    issues.append(f"Fixture {field} points in the wrong chronological direction")
    if not issues:
        print("PASS: navigation fixtures (seven total pages, at most five shown; first/middle/last/single; post and day endpoints)")
    return issues


def check_generated_navigation(directory: Path) -> list[str]:
    issues = []
    contracts = (
        ("pagination", "pagination-index", "NextPage", "PreviousPage"),
        ("permalinkpagination", "pagination-post", "PreviousPost", "NextPost"),
        ("daypagination", "pagination-day", "PreviousDayPage", "NextDayPage"),
    )
    for filename, case in page_fixtures().items():
        markup = PaginationMarkup()
        markup.feed((directory / filename).read_text(encoding="utf-8"))
        for flag, kind, older, newer in contracts:
            navs = [nav for nav in markup.navs if kind in nav["classes"]]
            if len(navs) != int(bool(case["_blocks"].get(flag))):
                issues.append(f"{filename}: missing or unexpected {kind} navigation")
                continue
            if not navs:
                continue
            nav = navs[0]
            for class_name, field in (("pagination-older", older), ("pagination-newer", newer)):
                links = [link for link in nav["links"] if class_name in link.get("class", "").split()]
                href = case.get(field, "")
                if (href and (len(links) != 1 or links[0].get("href") != href)) or (not href and links):
                    issues.append(f"{filename}: {class_name} must use {field}, including missing-endpoint cases")
            if kind == "pagination-index":
                expected = {str(page["PageNumber"]): page for page in case["_pages"]}
                if len(nav["numbers"]) > 5:
                    issues.append(f"{filename}: page-number group exceeds JumpPagination length=5")
                if len(nav["numbers"]) != len(expected) or {number["page"] for number in nav["numbers"]} != set(expected):
                    issues.append(f"{filename}: page-number group lost page data")
                for number in nav["numbers"]:
                    value = number["page"]
                    if value not in expected:
                        continue
                    if value == case["CurrentPage"]:
                        if number.get("aria-current") != "page" or number.get("href"):
                            issues.append(f"{filename}: current page must be identified and not linked")
                    elif number.get("href") != expected[value]["URL"]:
                        issues.append(f"{filename}: page {value} lost its JumpPage URL")
    if not issues:
        print("PASS: generated navigation retains chronological link slots, page numbers, current state, and both day navigations")
    return issues


def check_generated_content(directory: Path) -> list[str]:
    """Check retained user content and raw metadata, independently of layout classes.

    The browser checks the final caption flow, action placement, and compact-count
    presentation. Here we verify that template rendering supplies their inputs.
    """
    document = (directory / "index.html").read_text(encoding="utf-8")
    starts = list(re.finditer(r'<article\b[^>]*\bid="post-([0-9]+)"', document))
    fragments = {
        match.group(1): document[match.start():starts[number + 1].start() if number + 1 < len(starts) else len(document)]
        for number, match in enumerate(starts)
    }
    issues = []
    page_inputs = MetadataInputs()
    page_inputs.feed(document)
    if page_inputs.blog_name != BLOG_NAME:
        issues.append("Generated body must retain the global blog name outside Posts")
    for post in fixtures():
        fragment = fragments.get(str(post["PostID"]), "")
        if not fragment:
            issues.append(f"Generated preview is missing post {post['PostID']}")
            continue
        if str(post.get("_fixture_case", "")).startswith("npf-") and str(post.get("Body", "")) not in fragment:
            issues.append(f"Post {post['PostID']}: native NPF Body markup or payload was lost during rendering")
        for field in ("Caption", "Description"):
            value = str(post.get(field, ""))
            if value and value not in fragment:
                issues.append(f"Post {post['PostID']}: {field} content was lost during template rendering")
        if post["_type"] == "chat":
            for number, turn in enumerate(post.get("_lines", []), 1):
                for field in ("Label", "Line"):
                    value = turn.get(field, "")
                    expected = str(value) if isinstance(value, Raw) else escape(str(value), quote=True)
                    if expected and expected not in fragment:
                        issues.append(f"Post {post['PostID']}, chat line {number}: raw {field} input was lost during rendering")
        inputs = MetadataInputs()
        inputs.feed(fragment)
        for label, field in REACTION_FIELDS.items():
            matches = [item for item in inputs.counts if item.get("data-label") == label]
            if len(matches) != 1 or matches[0].get("data-count") != str(post[field]):
                issues.append(f"Post {post['PostID']}: {label} badge must retain exactly one full numeric {field} input")
        if len(inputs.reply_links) != 1 or inputs.reply_links[0].get("data-post-id") != str(post["PostID"]) or inputs.reply_links[0].get("href") != str(post["Permalink"]):
            issues.append(f"Post {post['PostID']}: comment link must retain its post ID and safe Permalink fallback")
        if inputs.like_blogs != [BLOG_NAME]:
            issues.append(f"Post {post['PostID']}: native like button lost its independent blog name")
        stamp = f"{post['Year']}-{post['MonthNumberWithZero']}-{post['DayOfMonthWithZero']}"
        if f'datetime="{stamp}"' not in fragment:
            issues.append(f"Post {post['PostID']}: machine-readable date was lost")
        for tag in post.get("_tags", []):
            if escape(str(tag["Tag"]), quote=True) not in fragment:
                issues.append(f"Post {post['PostID']}: a tag was lost during template rendering")
        if post.get("SourceURL") and escape(str(post["SourceURL"]), quote=True) not in fragment:
            issues.append(f"Post {post['PostID']}: content-source link was lost")
    permalink = (directory / "permalink.html").read_text(encoding="utf-8")
    if str(notes_fixture()) not in permalink:
        issues.append("Permalink preview lost original PostNotes markup, including note prose, links, or load-more link")
    if not issues:
        print("PASS: permalink retains complete PostNotes fixture with avatars, comments, links, and load-more link")
        print("PASS: generated posts retain captions, dates, tags, source links, and all three raw labeled reaction counts")
        print("PASS: chat rendering retains raw labels, whitespace, and inline HTML before browser formatting")
        print("PASS: global/native blog names and each comment link's post ID and Permalink fallback")
    return issues


def check_reblog_adoption(document: str) -> list[str]:
    """Protect the adopted trail inputs, inert fallback, and comparison baseline."""
    markers = ('Adopted reblog typography.', 'Adopted continuous reblog typography.')
    if not any(marker in document for marker in markers):
        return []
    issues = []
    if any(document.count(marker) != 1 for marker in markers):
        return ['Both reblog adoption markers must occur exactly once']
    try:
        baseline_path = ROOT / 'tools/fixtures/reblog-baseline.html'
        baseline_bytes = baseline_path.read_bytes()
        baseline = baseline_bytes.decode('utf-8')
        if hashlib.sha256(baseline_bytes).hexdigest() != '6785f6299f9328c2ae854ddc88ec1f6c82c388e5f08b6f571c9b0368becc4839':
            issues.append('The frozen pre-reblog comparison theme changed')
        if any(marker in baseline for marker in markers):
            issues.append('The pre-reblog comparison baseline already contains adoption markers')
        modules = []
        for name, folder in [('reblog_ui', 'reblog-ui'), ('reblog_continuous', 'reblog-continuous')]:
            spec = importlib.util.spec_from_file_location(name, ROOT / 'tools/fixtures' / folder / 'template.py')
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            modules.append(module)
        ui, continuous = modules
        separate = ui.transform(baseline)
        if ui.transform(document) != document or continuous.transform(document, ROOT) != document:
            issues.append('Applying an adopted reblog transform must leave the theme unchanged')
        import preview
        import reblog_preview
        if reblog_preview.design(document, ROOT / 'tools/fixtures/reblog-ui', 'current', source_root=ROOT) != baseline:
            issues.append('The old reblog comparison must use the frozen pre-reblog input')
        if reblog_preview.design(document, ROOT / 'tools/fixtures/reblog-ui', 'proposed', source_root=ROOT) != separate:
            issues.append('The separate-author comparison must remain the UI-only transformation')
        cases = {case['id']: case for case in json.loads((ROOT / 'tools/fixtures/reblog-continuous/cases.json').read_text())}
        nodes = parse(document)

        def active_frames(element):
            if element.tag == 'template':
                return 0
            return int(element.tag == 'iframe') + sum(active_frames(child) for child in element.children if isinstance(child, FixtureElement))

        for name in ('deactivated', 'media-trail', 'inert-embed', 'fallback-embed'):
            post = reblog_preview.fixture_post(cases[name], preview)
            output = render(nodes, {'Name': BLOG_NAME, '_posts': [post], '_blocks': {'permalinkpage': True}})
            tree = FixtureHTML(output).root
            authors = tree.find('p', 'reblog-author')
            for entry, author in zip(post['_reblogs'], authors):
                names = author.find('span', 'reblog-name')
                if len(names) != 1 or names[0].text() != entry['Username'] or str(entry['Body']) not in output:
                    issues.append(f'{name}: native author or body input was lost')
                links = author.find('a', 'reblog-author-link')
                expected = bool(entry['_blocks'].get('isactive') and entry['_blocks'].get('haspermalink'))
                if len(links) != int(expected) or expected and links[0].attrs.get('href') != entry['Permalink']:
                    issues.append(f'{name}: author attribution link does not respect active/permalink state')
            if len(authors) != len(post['_reblogs']):
                issues.append(f'{name}: native author count changed during template rendering')
            if name in ('inert-embed', 'fallback-embed'):
                captions = tree.find('div', 'reblog-caption')
                if len(captions) != 1:
                    issues.append(f'{name}: missing reblog caption container')
                    continue
                caption = captions[0]
                sources = caption.find('template', 'reblog-fallback-source')
                live = active_frames(caption)
                if len(sources) != 1 or len(sources[0].find('iframe')) != 1 or live != int(name == 'inert-embed'):
                    issues.append(f'{name}: the legacy iframe fallback must remain inert before JavaScript')
    except (OSError, UnicodeError, ValueError, KeyError, ImportError) as error:
        issues.append('Reblog adoption check: ' + str(error))
    if not issues:
        print('PASS: reblog authors/bodies, inactive links, inert iframe fallback, frozen baseline, and idempotent transforms')
    return issues


def check_poll_adoption(document: str) -> list[str]:
    """Check production mode independence and ordinary/explicit-caption inputs."""
    marker = 'Adopted poll typography.'
    if marker not in document:
        return []
    issues = []
    if document.count(marker) != 1 or 'dataset.pollMode' in document:
        issues.append('The adopted poll layout must be present once and independent of preview modes')
    try:
        baseline_bytes = (ROOT / 'tools/fixtures/poll-baseline.html').read_bytes()
        baseline = baseline_bytes.decode('utf-8')
        if hashlib.sha256(baseline_bytes).hexdigest() != '848cb49245fa2e1f662ff4f040e038f86e3b143ffa416c837d166249cd8d8cb2' or marker in baseline:
            issues.append('The frozen pre-poll input changed or already contains adopted poll typography')
        spec = importlib.util.spec_from_file_location('poll_adoption_check', ROOT / 'tools/fixtures/poll-adopted/template.py')
        adoption = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(adoption)
        if adoption.transform(document, ROOT) != document:
            issues.append('Applying the adopted poll transform must leave the theme unchanged')
        import poll_baseline
        import poll_preview
        import poll_side_preview
        if poll_baseline.comparison_baseline(document, ROOT) != baseline or poll_preview.design(document, ROOT / 'tools/fixtures/poll-ui', 'current', ROOT) != baseline:
            issues.append('Historical poll comparisons must use the frozen pre-poll input')
        if poll_side_preview.design(document, ROOT / 'tools/fixtures/poll-side', 'side', ROOT) != document:
            issues.append('The latest side comparison must display the actual adopted production theme')
        cases = json.loads((ROOT / 'tools/fixtures/poll-side/cases.json').read_text())
        captions = next(case for case in cases if case['id'] == 'caption')
        mixed = next(case for case in cases if case['id'] == 'mixed-image-gallery')
        if '<div class="npf_row">' not in mixed['before'] or '<figcaption' in mixed['before'] or mixed.get('after'):
            issues.append('Need the captionless native image-row/poll boundary fixture')
        ordinary = dict(next(post for post in fixtures() if post.get('_fixture_case') == 'npf-poll'))
        nodes = parse(document)
        for explicit in (False, True):
            post = {**ordinary, 'Body': Raw(poll_side_preview.poll_html(captions))} if explicit else ordinary
            output = render(nodes, {'Name': BLOG_NAME, '_posts': [post], '_blocks': {'permalinkpage': True}})
            tree = FixtureHTML(output).root
            if len(tree.find('section', 'poll-unit')) != int(explicit) or len(tree.find('div', 'poll-description')) != int(explicit):
                issues.append('Only explicitly marked poll units may supply a caption description')
            if str(post['Body']) not in output:
                issues.append('Native poll/prose or explicitly marked caption HTML was lost during rendering')
    except (OSError, UnicodeError, ValueError, KeyError, StopIteration, ImportError) as error:
        issues.append('Poll adoption check: ' + str(error))
    if not issues:
        print('PASS: poll mode independence, frozen comparison input, actual side source, ordinary prose, and explicit caption inputs')
    return issues


def check_npf_list_adoption(document: str) -> list[str]:
    marker = 'Adopted native NPF list hierarchy.'
    if marker not in document:
        return []
    issues = []
    try:
        directory = ROOT / 'tools/fixtures/npf-lists'
        spec = importlib.util.spec_from_file_location('npf_list_adoption_check', directory / 'template.py')
        adoption = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(adoption)
        if document.count(marker) != 1 or adoption.SOURCE not in document:
            issues.append('Native NPF list restoration needs one URI-encoded source and adoption marker')
        if adoption.transform(document, ROOT) != document:
            issues.append('Native NPF list adoption must be idempotent')
        restore_source = (directory / 'restore.js').read_text().strip()
        if any(chr(92) + letter in restore_source for letter in ('n', 'r')):
            issues.append('NPF list code must avoid CR/LF escapes rewritten by the Tumblr Customizer')
        if document.count(restore_source) != 1:
            issues.append('The adopted NPF list code must match its regression source')
        node = shutil.which('node')
        if node:
            result = subprocess.run([node, str(directory / 'test-plan.js')], text=True, capture_output=True)
            if result.returncode:
                issues.append('Native NPF list plan regression: ' + (result.stderr or result.stdout).strip())
        else:
            print('SKIP: native NPF list plan regression (Node.js is not installed)')
    except (OSError, ValueError, RuntimeError, ImportError) as error:
        issues.append('Native NPF list adoption check: ' + str(error))
    if not issues:
        print('PASS: native NPF list source, idempotent adoption, and list plan regressions')
    return issues


def check_speaker_adoption(document: str) -> list[str]:
    """Check historical transform reproducibility and current attribution inputs."""
    marker = 'Local speaker identity prototype v2.'
    if marker not in document:
        return []
    issues = []
    try:
        trails = re.findall(r'\{block:Reblogs\}(.*?)\{/block:Reblogs\}', document, re.S | re.I)
        if any(trail.casefold().count('{block:isoriginalentry}') != 1 for trail in trails):
            issues.append('Each Reblogs scope must read isOriginalEntry only once on its outer section')
        baseline_bytes = (ROOT / 'tools/fixtures/speakers-baseline.html').read_bytes()
        if hashlib.sha256(baseline_bytes).hexdigest() != '6c73774ddfe5dc3ea61fdbe755a24a7701ddefb024352347427d9075dbbaf012':
            issues.append('The frozen pre-speaker comparison theme changed')
        directory = ROOT / 'tools/fixtures/speakers-ui'
        modules = []
        for name in ('template', 'media'):
            spec = importlib.util.spec_from_file_location('speaker_check_' + name, directory / (name + '.py'))
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            modules.append(module)
        labels, media = modules
        # Freeze the accepted transformation, not the evolving production theme.
        # Independent additions must still pass the current-theme invariants below.
        accepted = media.transform(labels.transform(baseline_bytes.decode('utf-8')))
        if hashlib.sha256(accepted.encode('utf-8')).hexdigest() != '17e59a64e3c484948d88a04abde7202c2bc4c52ba7f29e987e94ea93e8f66534':
            issues.append('The accepted speaker transformations no longer reproduce their frozen result')
        if labels.transform(document) != document or media.transform(document) != document:
            issues.append('Adopted speaker transformations must be idempotent')
        import preview
        import reblog_preview
        cases = {case['id']: case for case in json.loads((directory / 'cases.json').read_text())}
        post = reblog_preview.fixture_post(cases['answer-many'], preview)
        output = render(parse(document), {'Name': BLOG_NAME, 'PortraitURL-64': 'owner.png', '_posts': [post], '_blocks': {}})
        tree = FixtureHTML(output).root

        def active(element):
            if element.tag in ('template', 'noscript'):
                return
            yield element
            for child in element.children:
                if isinstance(child, FixtureElement):
                    yield from active(child)

        elements = list(active(tree))
        authors = [element for element in elements if element.tag == 'p' and 'reblog-author' in element.attrs.get('class', '').split()]
        if len(authors) != len(post['_reblogs']):
            issues.append('Native Answer commentary must retain each supplied author exactly once')
        for entry, author in zip(post['_reblogs'], authors):
            names = author.find('span', 'reblog-name')
            portraits = author.find('span', 'speaker-avatar')
            if len(names) != 1 or names[0].text() != entry['Username'] or len(portraits) != 1 or portraits[0].attrs.get('data-avatar') != entry.get('PortraitURL-64', ''):
                issues.append('Native Answer commentary lost its author name or independent portrait input')
        if not str(post['Question']) or output.count(str(post['Question'])) != 1 or output.count(str(post['Answer'])) != 1:
            issues.append('Question and original Answer must each be emitted exactly once outside the commentary trail')
        sources = tree.find('template', 'answer-native-fallback-source')
        if len(sources) != 1 or str(post['Replies']) not in output or 'speaker-owner-source' not in document:
            issues.append('Answer Replies need an inert fallback and a separately scoped owner identity')
        noscripts = tree.find('noscript')
        if len(noscripts) != 1 or len(noscripts[0].find('div', 'answer-replies')) != 1 or noscripts[0].find('div', 'answer-original'):
            issues.append('Without JavaScript the legacy Replies must remain available once without repeating the original Answer')
        elif '.answer-native-trail{display:none}' not in noscripts[0].text():
            issues.append('The no-script fallback must hide the native commentary to avoid duplicate bodies')
    except (OSError, UnicodeError, ValueError, KeyError, ImportError) as error:
        issues.append('Speaker adoption check: ' + str(error))
    if not issues:
        print('PASS: frozen speaker transform reproducibility, current-theme idempotence, native Answer authors/portraits, one original Answer, and inert Replies fallback')
    return issues


def main() -> int:
    theme = ROOT / "nagame-theme.html"
    try:
        document = theme.read_text(encoding="utf-8")
        parse(document)
        if build_theme() != theme.read_bytes():
            print("FAIL: generated HTML is stale; run python3 tools/build_theme.py", file=sys.stderr)
            return 1
        print("PASS: editable source and distributed HTML match")
        issues = source_issues(document, theme.name) + check_fixture_coverage() + check_page_fixture_coverage() + check_reblog_adoption(document) + check_poll_adoption(document) + check_npf_list_adoption(document) + check_speaker_adoption(document)
        issues += check_color_mode(document)
    except (OSError, UnicodeError, ValueError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    if issues:
        for issue in issues:
            print(f"FAIL: {issue}", file=sys.stderr)
        return 1
    print("PASS: Tumblr block pairs")
    print("PASS: inline scripts contain no Tumblr-sensitive brace tokens; script text is ASCII")

    # Regenerate fixtures in a temporary directory so local preview settings stay intact.
    with tempfile.TemporaryDirectory(prefix="nagame-check-") as temporary:
        directory = Path(temporary)
        result = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "preview.py"), "--output-dir", str(directory)],
            text=True, capture_output=True,
        )
        if result.returncode:
            print("FAIL: preview generation\n" + (result.stderr or result.stdout).strip(), file=sys.stderr)
            return 1
        expected = set(PREVIEW_PAGES)
        if not expected.issubset({page.name for page in directory.glob("*.html")}):
            print("FAIL: preview generation did not create all navigation cases", file=sys.stderr)
            return 1
        print(f"PASS: preview generation ({len(expected)} listing, post, day, and search cases)")
        issues = check_generated_content(directory) + check_generated_navigation(directory)
        if issues:
            for issue in issues:
                print(f"FAIL: {issue}", file=sys.stderr)
            return 1
        node = shutil.which("node")
        if node:
            issues = check_generated_javascript(node, directory)
            if issues:
                for issue in issues:
                    print(f"FAIL: {issue}", file=sys.stderr)
                return 1
        else:
            print("SKIP: node --check (Node.js is not installed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

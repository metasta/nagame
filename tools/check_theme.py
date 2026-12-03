#!/usr/bin/env python3
"""Check the Tumblr template and generated JavaScript without extra packages.

The Customizer has been observed to remove simple braced tokens even inside
JavaScript (including ${name} and regex quantifiers such as {4}). Separately,
this project's inline scripts stay ASCII to avoid encoding-dependent transfers;
Unicode escapes are allowed. These checks do not replace Tumblr's template engine.
"""

from __future__ import annotations

from dataclasses import dataclass
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from preview import BLOG_DESCRIPTION, fixtures, parse, plain, render


ROOT = Path(__file__).resolve().parent.parent
BRACED_TOKEN = re.compile(r"\{[A-Za-z0-9_]+\}")
NON_ASCII = re.compile(r"[^\x00-\x7f]")
JAVASCRIPT_TYPES = {"", "module", "text/javascript", "application/javascript"}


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
    tags = [tag.get("Tag", "") for post in posts for tag in post.get("_tags", [])]
    if not tags or max(map(len, tags)) < 40:
        issues.append("Metadata fixtures need at least one tag longer than 40 characters")
    description = str(BLOG_DESCRIPTION)
    if len(plain(description)) < 140 or description.count("<p>") < 2 or "<ruby>" not in description or "<a " not in description:
        issues.append("Blog description fixture needs multiple paragraphs, ruby, a link, and at least 140 characters")
    lengths = {post.get("Length") for post in posts if post["_type"] == "quote"}
    if not {"short", "medium", "long"}.issubset(lengths):
        issues.append("Quote fixtures need short, medium, and long variants")
    links = [post for post in posts if post["_type"] == "link"]
    if not any(post.get("_blocks", {}).get("thumbnail") is False and len(plain(post.get("Description", ""))) < 60 for post in links):
        issues.append("Link fixtures need a short description without a thumbnail")
    if not any(len(plain(post.get("Description", ""))) > 500 for post in links):
        issues.append("Link fixtures need a long description")
    like = render(parse('{LikeButton size="20" color="black"}'), {})
    reblog = render(parse('{ReblogButton size="20" color="black"}'), {})
    if not like.startswith('<iframe ') or 'width="20" height="20"' not in like or 'srcdoc="' not in like or ' src=' in like:
        issues.append("Like fixture must be a 20px iframe with local srcdoc content")
    if '<meta charset="utf-8">' not in unescape(like) or 'aria-label="いいね"' not in like or '♥' not in like:
        issues.append("Like iframe fixture needs UTF-8 content, an accessible label, and a heart icon")
    if not reblog.startswith('<button ') or '↻' not in reblog:
        issues.append("Reblog fixture must remain a button with a reblog icon")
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
        print("PASS: fixture data (short/long captions, long tags, blog description, quote/link variants)")
        print("PASS: PhotosetLayout 111/12/21/3 image counts, dimensions, alt text, and Photos loop expansion")
        print("PASS: multi-image photoset row with aspect-ratio sum below 1")
        print("PASS: reaction fixtures (20px like iframe inside post-actions; reblog button)")
        print("PASS: preview-marker-only fixture (no visible body; normal metadata)")
    return issues


def main() -> int:
    theme = ROOT / "nagame-theme.html"
    try:
        document = theme.read_text(encoding="utf-8")
        parse(document)
        issues = source_issues(document, theme.name) + check_fixture_coverage()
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
        expected = {"index.html", "empty.html", "permalink.html"}
        if not expected.issubset({page.name for page in directory.glob("*.html")}):
            print("FAIL: preview generation did not create all three pages", file=sys.stderr)
            return 1
        print("PASS: preview generation (index, empty search, permalink)")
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

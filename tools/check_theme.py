#!/usr/bin/env python3
"""Check the Tumblr template and generated JavaScript without extra packages.

The Customizer has been observed to remove simple braced tokens even inside
JavaScript (including ${name} and regex quantifiers such as {4}). Separately,
this project's inline scripts stay ASCII to avoid encoding-dependent transfers;
Unicode escapes are allowed. These checks do not replace Tumblr's template engine.
"""

from __future__ import annotations

from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from preview import parse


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


def main() -> int:
    theme = ROOT / "nagame-theme.html"
    try:
        document = theme.read_text(encoding="utf-8")
        parse(document)
        issues = source_issues(document, theme.name)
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

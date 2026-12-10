#!/usr/bin/env python3
"""Check install-page copying, downloads and the distributable without browsers.

Python checks the finished HTML and ZIP. When Node is available, the actual page
script also runs against small DOM/Clipboard doubles and Node's real Blob.
Browser rendering, native clipboard permissions and downloads need a browser.
"""

from __future__ import annotations

import base64
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent.parent
JAVASCRIPT_TYPES = {"", "module", "text/javascript", "application/javascript"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


class Page(HTMLParser):
    def __init__(self, html: bytes):
        super().__init__(convert_charrefs=True)
        self.ids: dict[str, dict] = {}
        self.scripts: list[dict] = []
        self.stack: list[dict] = []
        self.feed(html.decode("utf-8"))

    def handle_starttag(self, tag, attrs):
        node = {"tag": tag, "attrs": dict(attrs), "text": ""}
        identifier = node["attrs"].get("id")
        if identifier:
            assert identifier not in self.ids, "duplicate install-page id: " + identifier
            self.ids[identifier] = node
        if tag == "script":
            self.scripts.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index]["tag"] == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        for node in self.stack:
            node["text"] += data


def fixtures(version: str) -> list[tuple[str, bytes]]:
    cases = [
        ("leading-lf", b"\n<!doctype html>\n<html><body>{block:Text}{Body}{/block:Text}</body></html>\n"),
        ("crlf", b"<!doctype html>\r\n<html>\r\n{block:Title}<h1>{Title}</h1>{/block:Title}\r\n</html>\r\n"),
        ("mixed-newlines", b"\r\n<!doctype html>\n<html>\r<p>one</p>\r\n<p>two</p>\n</html>\r"),
        ("unicode-and-inert-html", (
            "\n<!doctype html>\r\n<html><body>長雨・𠮟・花\U000e0100・か\u3099・&amp;・“引用”\n"
            "{block:Text}{Body}{/block:Text} @@VERSION@@ @@THEME_BASE64@@\r\n"
            '</textarea><script>globalThis.__nagameInstallProbe = "executed";</script>'
            '<img src=x onerror="globalThis.__nagameInstallProbe=1">\n'
            '<!-- </script><script>globalThis.__nagameInstallProbe=2</script> -->\n'
            "</body></html>\r\n"
        ).encode("utf-8")),
    ]
    result = []
    for name, source in cases:
        newline = b"\r\n" if name in {"crlf", "mixed-newlines"} else b"\n"
        comment = b"<!-- nagame v" + version.encode("ascii") + newline + b"-->" + newline
        offset = source.index(b"<!doctype")
        result.append((name, source[:offset] + comment + source[offset:]))
    return result


def inspect_render(name: str, source: bytes, html: bytes) -> dict:
    page = Page(html)
    for identifier in ("copy-theme", "save-theme", "copy-status", "source-panel", "theme-source", "select-theme", "theme-payload"):
        assert identifier in page.ids, name + ": missing #" + identifier
    field = page.ids["theme-source"]
    assert field["tag"] == "textarea" and "readonly" in field["attrs"], name + ": source fallback must be a readonly textarea"
    assert field["text"], name + ": source fallback must also exist before JavaScript"
    normalize = lambda text: text.replace("\r\n", "\n").replace("\r", "\n")
    assert normalize(source.decode("utf-8")) in normalize(field["text"]), name + ": no-JavaScript source fallback lost theme content"
    status = page.ids["copy-status"]
    assert status["attrs"].get("aria-live") in {"polite", "assertive"} or status["attrs"].get("role") == "status", name + ": status must announce copy results"
    payload = page.ids["theme-payload"]
    assert payload["tag"] == "script", name + ": expected an inert payload script"
    assert payload["attrs"].get("type", "").lower() not in JAVASCRIPT_TYPES, name + ": theme payload is executable"
    decoded = base64.b64decode("".join(payload["text"].split()), validate=True)
    assert decoded == source, name + ": embedded bytes changed"
    executable = [node for node in page.scripts if node["attrs"].get("type", "").lower() in JAVASCRIPT_TYPES]
    assert executable and all(not node["attrs"].get("src") for node in executable), name + ": install runtime must be self-contained"
    assert all("__nagameInstallProbe" not in node["text"] for node in executable), name + ": theme script escaped its inert payload"
    return {"name": name, "elements": page.ids, "scripts": [node["text"] for node in executable], "base64": base64.b64encode(source).decode("ascii")}


def check_package(package_theme, source_ref: str) -> int:
    with tempfile.TemporaryDirectory(prefix="nagame-install-check-") as temporary:
        root = Path(temporary)
        first = package_theme.package(root / "first", source_ref)
        second = package_theme.package(root / "second", source_ref)
        assert first.read_bytes() == second.read_bytes(), "ZIP output is not deterministic"
        with ZipFile(first) as archive:
            entries = archive.namelist()
            assert len(entries) == len(set(entries)) == 6, "ZIP must contain exactly six distinct files"
            expected = {"nagame-theme.html", "install.html", "README.md", "LICENSE.txt", "CHANGELOG.md", "SHA256SUMS"}
            assert {Path(name).name for name in entries} == expected, "unexpected distribution contents"
            prefixes = {name.rsplit("/", 1)[0] for name in entries}
            assert len(prefixes) == 1 and all(len(name.split("/")) == 2 for name in entries), "ZIP paths must stay inside one distribution directory"
            payload = {Path(name).name: archive.read(name) for name in entries}
        assert payload["nagame-theme.html"] == (ROOT / "nagame-theme.html").read_bytes(), "packaging changed the theme bytes"
        checksums = {}
        for line in payload["SHA256SUMS"].decode("ascii").splitlines():
            match = re.fullmatch(r"([0-9a-f]{64})  ([A-Za-z0-9._-]+)", line)
            assert match and match[2] not in checksums, "malformed/duplicate checksum entry"
            checksums[match[2]] = match[1]
        assert set(checksums) == expected - {"SHA256SUMS"}, "checksum manifest must cover the other five files"
        assert all(hashlib.sha256(payload[name]).hexdigest() == value for name, value in checksums.items()), "ZIP checksum mismatch"
        readme = payload["README.md"].decode("utf-8")
        destinations = re.findall(r"\]\(\s*(<[^>\n]*>|[^\s)]+)", readme)
        destinations += re.findall(r"(?m)^[ \t]{0,3}\[[^\]\n]+\]:[ \t]*(<[^>\n]*>|[^\s]+)", readme)
        bundled = set()
        for target in destinations:
            parts = urlsplit(target.strip("<>"))
            if parts.scheme or parts.netloc or not parts.path:
                continue
            path = posixpath.normpath(unquote(parts.path))
            assert path in expected, "bundled README contains a broken relative link: " + target
            bundled.add(path)
        page = inspect_render("packaged-theme", payload["nagame-theme.html"], payload["install.html"])
        assert page["base64"] == base64.b64encode(payload["nagame-theme.html"]).decode("ascii")
    # Explicitly exercise bundled links alongside links to source-only docs.
    sample = "[install](install.html) [theme](nagame-theme.html) [readme](README.md#options) [docs](docs/layout.md#layout)\n[notes]: docs/development.md\n"
    rewritten = package_theme.rewrite_links(sample, source_ref)
    assert "(install.html)" in rewritten and "(nagame-theme.html)" in rewritten and "(README.md#options)" in rewritten, "bundled links must stay local"
    assert "https://github.com/metasta/nagame/blob/fixture%2Finstall-check/docs/layout.md#layout" in rewritten, "source-only documentation must use the specified source ref"
    try:
        package_theme.rewrite_links("[outside](../outside.md)", source_ref)
    except ValueError:
        pass
    else:
        raise AssertionError("README link escaped the source repository")
    return 6


def check_install() -> tuple[int, int, bool]:
    # Imports stay local so a missing implementation produces a useful failure.
    import build_install
    import package_theme

    current = (ROOT / "nagame-theme.html").read_bytes()
    match = re.search(rb"<!--\s*nagame v([A-Za-z0-9][A-Za-z0-9._+-]*)\s", current)
    assert match, "theme version comment is missing"
    version = match[1].decode("ascii")
    source_ref = "fixture/install-check"
    cases = []
    for name, source in fixtures(version) + [("current-theme", current)]:
        first = build_install.render_install(source, version, source_ref)
        assert isinstance(first, bytes), "render_install must return bytes"
        assert first == build_install.render_install(source, version, source_ref), name + ": render is not deterministic"
        cases.append(inspect_render(name, source, first))
    node = shutil.which("node")
    if node:
        result = subprocess.run([node, str(ROOT / "tools/install_page/test_copy.js")], input=json.dumps({"cases": cases}, ensure_ascii=True), text=True, capture_output=True)
        assert result.returncode == 0, "install UI behavior failed:\n" + result.stdout + result.stderr
        print(result.stdout.strip())
    files = check_package(package_theme, source_ref)
    return len(cases), files, bool(node)


def main() -> int:
    try:
        cases, files, node = check_install()
    except (AssertionError, ImportError, OSError, UnicodeError, ValueError) as error:
        print("FAIL: " + str(error), file=sys.stderr)
        return 1
    print(f"OK: install page ({cases} byte-preservation fixtures, deterministic {files}-file ZIP, checksums and bundled links)")
    if not node:
        print("SKIP: Node unavailable; Clipboard and Blob behavior need Node or browser verification")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

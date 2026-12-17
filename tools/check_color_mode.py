#!/usr/bin/env python3
"""Exercise the theme's actual color-mode scripts with Node's standard VM.

The DOM mock covers preference selection and storage events, not CSS rendering.
Static checks separately protect the no-JavaScript attributes and CSS routes.
"""

from __future__ import annotations

import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parent.parent
MODES = {"auto", "light", "dark"}
SETTING = "{select:Color mode}"


class ColorModeParts(HTMLParser):
    def __init__(self, document: str):
        super().__init__(convert_charrefs=False)
        self.order = 0
        self.roots = []
        self.scripts = []
        self.styles = []
        self.stylesheet_orders = []
        self.controls = []
        self.labels = []
        self.script = None
        self.style = None
        self.control = None
        self.feed(document)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.order += 1
        attrs = dict(attrs)
        if tag == "html":
            self.roots.append(attrs)
        elif tag == "label":
            self.labels.append(attrs)
        elif tag == "select" and attrs.get("id") == "color-mode-select":
            self.control = {"attrs": attrs, "label": self.labels[-1] if self.labels else {},
                            "options": [], "start": self.order, "end": None}
            self.controls.append(self.control)
        elif tag == "option" and self.control is not None:
            self.control["options"].append(attrs.get("value"))
        elif tag == "script":
            self.script = {"attrs": attrs, "start": self.order, "text": ""}
            self.scripts.append(self.script)
        elif tag == "style":
            self.style = {"text": ""}
            self.styles.append(self.style)
            self.stylesheet_orders.append(self.order)
        elif tag == "link" and "stylesheet" in attrs.get("rel", "").split():
            self.stylesheet_orders.append(self.order)

    def handle_data(self, data):
        if self.script is not None:
            self.script["text"] += data
        if self.style is not None:
            self.style["text"] += data

    def handle_endtag(self, tag):
        self.order += 1
        if tag == "script":
            self.script = None
        elif tag == "style":
            self.style = None
        elif tag == "label" and self.labels:
            self.labels.pop()
        elif tag == "select" and self.control is not None:
            self.control["end"] = self.order
            self.control = None


def css_rules(css: str):
    """Read balanced rule blocks, ignoring comments and quoted braces."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    position = 0
    while (opening := css.find("{", position)) >= 0:
        depth, quote, escaped = 1, "", False
        for closing in range(opening + 1, len(css)):
            char = css[closing]
            if quote:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == quote:
                    quote = ""
            elif char in "\"'":
                quote = char
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    yield css[position:opening].strip(), css[opening + 1:closing]
                    position = closing + 1
                    break
        else:
            raise ValueError("Unclosed CSS rule in color-mode input")


def dark_palette(body: str) -> bool:
    return bool(re.search(r"\bcolor-scheme\s*:\s*dark\s*;", body)) and all(
        re.search(r"--" + token + r"\s*:\s*var\(\s*--dark-" + token + r"\s*\)\s*;", body)
        for token in ("ink", "paper", "link")
    )


def script_inputs(document: str) -> dict:
    parts = ColorModeParts(document)
    if len(parts.roots) != 1 or len(parts.controls) != 1:
        raise ValueError("Color mode needs one html root and one selection control")
    attrs, control = parts.roots[0], parts.controls[0]
    if any(attrs.get(name) != SETTING for name in ("data-default-color-mode", "data-color-mode")):
        raise ValueError("Without JavaScript both color-mode attributes must retain the author's selection")
    if len(control["options"]) != 3 or set(control["options"]) != MODES or "hidden" not in control["label"]:
        raise ValueError("Color-mode choices must be auto/light/dark and hidden until JavaScript is ready")
    if not parts.scripts or "src" in parts.scripts[0]["attrs"] or not parts.stylesheet_orders:
        raise ValueError("Color mode needs an inline startup script before theme styles")
    startup = parts.scripts[0]
    if startup["start"] >= min(parts.stylesheet_orders) or startup["start"] >= control["start"]:
        raise ValueError("Saved color mode must be applied before styles and before the selection UI")
    if control["end"] is None:
        raise ValueError("Unclosed color-mode selection control")
    following = next((script for script in parts.scripts if script["start"] > control["end"]), None)
    if following is None or "src" in following["attrs"]:
        raise ValueError("The color-mode selection UI needs its following inline script")

    rules = list(css_rules("\n".join(style["text"] for style in parts.styles)))
    light = any(selector == ":root" and re.search(r"\bcolor-scheme\s*:\s*light\s*;", body)
                for selector, body in rules)
    auto, explicit = False, False
    for query, body in rules:
        if not query.startswith("@media"):
            continue
        for selector, declarations in css_rules(body):
            if not dark_palette(declarations):
                continue
            excludes = all(re.search(r":not\(\s*\[data-color-mode\s*=\s*[\"']?" + mode
                                     + r"[\"']?\s*\]\s*\)", selector) for mode in ("light", "dark"))
            if re.search(r"prefers-color-scheme\s*:\s*dark", query) and ":root" in selector and excludes:
                auto = True
            if re.search(r":root\s*\[data-color-mode\s*=\s*[\"']?dark[\"']?\s*\]", selector):
                explicit = True
    if not (light and auto and explicit):
        raise ValueError("CSS must retain light defaults, OS-driven auto dark, and explicit dark palettes")
    return {"startup": startup["text"], "ui": following["text"], "root": attrs,
            "hidden": "hidden" in control["label"], "firstOption": control["options"][0]}


VM_CHECKS = r"""
'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');
const input = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const key = 'nagame-color-mode';
const modes = ['auto', 'light', 'dark'];
let startups = 0;

function target() {
  const listeners = new Map();
  return {
    addEventListener(type, fn) {
      if (!listeners.has(type)) listeners.set(type, []);
      listeners.get(type).push(fn);
    },
    dispatch(type, event) {
      for (const fn of listeners.get(type) || []) fn.call(this, event);
    }
  };
}

function boot(author, saved, expected, failures = {}) {
  const resolve = value => value.replace('{select:Color mode}', author);
  const root = {dataset: {
    defaultColorMode: resolve(input.root['data-default-color-mode']),
    colorMode: resolve(input.root['data-color-mode'])
  }};
  assert.equal(root.dataset.colorMode, author, 'No-JavaScript author default');
  const label = {hidden: input.hidden};
  const select = Object.assign(target(), {
    value: input.firstOption,
    closest(selector) { assert.equal(selector, 'label'); return label; }
  });
  let phase = 'startup';
  const document = {
    documentElement: root,
    getElementById(id) {
      assert.equal(phase, 'ui', 'Startup must work before the selection UI exists');
      assert.equal(id, 'color-mode-select');
      return select;
    }
  };
  const writes = [];
  let stored = saved;
  const storage = {
    getItem(name) {
      assert.equal(name, key);
      if (failures.read) throw new Error('Storage read denied');
      return stored;
    },
    setItem(name, value) {
      assert.equal(name, key);
      writes.push([name, value]);
      if (failures.write) throw new Error('Storage write denied');
      stored = value;
    }
  };
  const window = target();
  const sandbox = {document, window};
  Object.defineProperty(sandbox, 'localStorage', {get() {
    if (failures.access) throw new Error('Storage access denied');
    return storage;
  }});
  const context = vm.createContext(sandbox);
  vm.runInContext(input.startup, context, {timeout: 1000, filename: 'theme-color-startup.js'});
  assert.equal(root.dataset.colorMode, expected, 'Saved preference must apply before styles/UI');
  assert.equal(label.hidden, true, 'The early script must not expose an uninitialized UI');
  phase = 'ui';
  vm.runInContext(input.ui, context, {timeout: 1000, filename: 'theme-color-ui.js'});
  assert.equal(root.dataset.colorMode, expected);
  assert.equal(select.value, expected, 'Selection must match the first rendered mode');
  assert.equal(label.hidden, false, 'Selection becomes available after initialization');
  assert.equal(writes.length, 0, 'Initialization must not overwrite a stored preference');
  startups++;
  return {
    writes,
    stored: () => stored,
    expect(mode) {
      assert.equal(root.dataset.colorMode, mode);
      assert.equal(select.value, mode);
    },
    choose(mode) { select.value = mode; select.dispatch('change', {target: select}); },
    sync(name, value) { window.dispatch('storage', {key: name, newValue: value, storageArea: storage}); }
  };
}

// Expected outcomes are product requirements; both scripts come from the HTML.
for (const author of modes) {
  boot(author, null, author);
  boot(author, 'invalid-mode', author);
  for (const saved of modes) boot(author, saved, saved);
  const normal = boot(author, null, author);
  for (const selected of ['dark', 'light', 'auto']) {
    normal.choose(selected);
    normal.expect(selected);
    assert.equal(normal.stored(), selected, 'User selection must persist');
  }
  assert.deepEqual(normal.writes.map(item => item[1]), ['dark', 'light', 'auto']);

  const unreadable = boot(author, 'dark', author, {read: true});
  unreadable.choose('light');
  unreadable.expect('light');
  assert.equal(unreadable.stored(), 'light', 'A read failure must not disable later selection');
  const unwritable = boot(author, 'auto', 'auto', {write: true});
  for (const selected of ['dark', 'light', 'auto']) {
    unwritable.choose(selected);
    unwritable.expect(selected);
  }
  const inaccessible = boot(author, 'dark', author, {access: true});
  inaccessible.choose('light');
  inaccessible.expect('light');
  inaccessible.choose('dark');
  inaccessible.expect('dark');

  const tabs = boot(author, 'light', 'light');
  tabs.sync('unrelated-key', 'dark');
  tabs.expect('light');
  for (const saved of modes) {
    tabs.sync(key, saved);
    tabs.expect(saved);
  }
  tabs.sync(key, 'invalid-mode');
  tabs.expect(author);
  tabs.sync(key, 'dark');
  tabs.sync(key, null);
  tabs.expect(author);
  tabs.sync(key, 'light');
  tabs.sync(null, null);
  tabs.expect(author);
  assert.equal(tabs.writes.length, 0, 'Cross-tab updates must not save again');
}
console.log('PASS: actual color-mode scripts (' + startups + ' startups; saved/invalid preferences, selection, storage exceptions, cross-tab updates/removal/clear)');
"""


def check_color_mode(document: str) -> list[str]:
    try:
        inputs = script_inputs(document)
    except ValueError as error:
        return ["Color mode: " + str(error)]
    print("PASS: color-mode no-JavaScript attributes and CSS auto/explicit palette routes")
    node = shutil.which("node")
    if node is None:
        print("SKIP: color-mode script behavior (Node.js is not installed)")
        return []
    try:
        result = subprocess.run([node, "-e", VM_CHECKS], input=json.dumps(inputs),
                                text=True, capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as error:
        return ["Color-mode script behavior: " + str(error)]
    if result.returncode:
        return ["Color-mode script behavior:\n" + (result.stderr or result.stdout).strip()]
    print(result.stdout.strip())
    return []


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--theme", type=Path, default=ROOT / "nagame-theme.html")
    args = parser.parse_args()
    try:
        issues = check_color_mode(args.theme.read_text(encoding="utf-8"))
    except (OSError, UnicodeError) as error:
        issues = [str(error)]
    for issue in issues:
        print("FAIL: " + issue, file=sys.stderr)
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())

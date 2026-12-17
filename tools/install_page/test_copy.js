/* Behavior checks for the real install-page script; no browser or packages. */
"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const { Blob } = require("node:buffer");

const input = JSON.parse(fs.readFileSync(0, "utf8"));
const successMessage = /コピー(?:が|を)?(?:完了|しました)|copied|success/iu;
const manualMessage = /手動|選択|select|manual/iu;

class Element {
  constructor(tag, attrs = {}, text = "") {
    this.tagName = tag.toUpperCase();
    this.attributes = { ...attrs };
    this.id = attrs.id || "";
    this.textContent = text;
    this.listeners = new Map();
    this.children = [];
    this.dataset = {};
    this.style = {};
    this.open = Object.hasOwn(attrs, "open");
    this.hidden = Object.hasOwn(attrs, "hidden");
    this.disabled = Object.hasOwn(attrs, "disabled");
    this.readOnly = Object.hasOwn(attrs, "readonly");
    this.focusCount = 0;
    this.selectionStart = 0;
    this.selectionEnd = 0;
    // A real textarea normalizes line endings; the parser also ignores its
    // first LF. Copy must therefore use the original decoded payload instead.
    this.value = tag === "textarea" ? text.replace(/^\r?\n/u, "") : "";
    this.classList = { add() {}, remove() {}, toggle() {} };
  }
  set value(value) { this._value = String(value).replace(/\r\n?/gu, "\n"); }
  get value() { return this._value; }
  set innerText(value) { this.textContent = value; }
  get innerText() { return this.textContent; }
  addEventListener(type, callback) {
    if (!this.listeners.has(type)) this.listeners.set(type, []);
    this.listeners.get(type).push(callback);
  }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  getAttribute(name) { return Object.hasOwn(this.attributes, name) ? this.attributes[name] : null; }
  hasAttribute(name) { return Object.hasOwn(this.attributes, name); }
  removeAttribute(name) { delete this.attributes[name]; }
  focus() { this.focusCount += 1; }
  select() { this.selectionStart = 0; this.selectionEnd = this.value.length; }
  setSelectionRange(start, end) { this.selectionStart = start; this.selectionEnd = end; }
  appendChild(child) { this.children.push(child); child.parentNode = this; return child; }
  append(child) { return this.appendChild(child); }
  removeChild(child) { this.children = this.children.filter(item => item !== child); }
  remove() { if (this.parentNode) this.parentNode.removeChild(this); }
  click() {
    if (this.disabled) return;
    if (this.tagName === "A") this.owner.downloads.push({ href: this.href, download: this.download });
    const event = { preventDefault() {}, target: this, currentTarget: this };
    for (const callback of this.listeners.get("click") || []) callback(event);
    if (this.onclick) this.onclick(event);
  }
}

async function flush() {
  for (let index = 0; index < 8; index += 1) await Promise.resolve();
}

function setup(fixture, clipboardMode) {
  const elements = new Map(Object.entries(fixture.elements).map(([id, node]) => [id, new Element(node.tag, node.attrs, node.text)]));
  const state = { calls: [], blobs: [], downloads: [], revoked: [], timers: [] };
  const document = new Element("document");
  document.readyState = "loading";
  document.body = new Element("body");
  document.documentElement = new Element("html");
  document.getElementById = id => elements.get(id) || null;
  document.querySelector = selector => selector.startsWith("#") ? elements.get(selector.slice(1)) || null : null;
  document.querySelectorAll = selector => {
    const node = document.querySelector(selector);
    return node ? [node] : [];
  };
  document.createElement = tag => {
    const element = new Element(tag);
    element.owner = state;
    return element;
  };
  document.execCommand = () => false;
  let resolveCopy;
  const navigator = {};
  if (clipboardMode !== "absent") {
    navigator.clipboard = {
      writeText(value) {
        state.calls.push(value);
        if (clipboardMode === "rejected") return Promise.reject(new Error("Clipboard permission denied by test"));
        return new Promise(resolve => { resolveCopy = resolve; });
      }
    };
  }
  class ObjectURL extends URL {
    static createObjectURL(blob) {
      state.blobs.push(blob);
      return "blob:nagame-test-" + state.blobs.length;
    }
    static revokeObjectURL(url) { state.revoked.push(url); }
  }
  const context = vm.createContext({ document, navigator, isSecureContext: true,
    TextDecoder, TextEncoder, Blob, URL: ObjectURL,
    atob: text => Buffer.from(text, "base64").toString("binary"),
    btoa: text => Buffer.from(text, "binary").toString("base64"),
    setTimeout: callback => { state.timers.push(callback); return state.timers.length; },
    clearTimeout() {}, console
  });
  context.window = context;
  context.self = context;
  context.addEventListener = document.addEventListener.bind(document);
  for (const [index, script] of fixture.scripts.entries()) {
    vm.runInContext(script, context, { filename: fixture.name + "/install-script-" + index + ".js", timeout: 2000 });
  }
  for (const callback of document.listeners.get("DOMContentLoaded") || []) callback();
  for (const callback of document.listeners.get("load") || []) callback();
  document.readyState = "complete";
  return { elements, state, context, resolve: () => { assert.ok(resolveCopy, "copy never reached Clipboard.writeText"); resolveCopy(); } };
}

function assertManual(fixture, env) {
  const field = env.elements.get("theme-source");
  const expected = Buffer.from(fixture.base64, "base64").toString("utf8").replace(/\r\n?/gu, "\n");
  assert.equal(field.value, expected, fixture.name + ": manual fallback lost text");
  assert.equal(env.elements.get("source-panel").open, true, fixture.name + ": manual source panel stayed closed");
  assert.ok(field.focusCount > 0, fixture.name + ": manual source was not focused");
  assert.equal(field.selectionStart, 0, fixture.name + ": selection does not start at the beginning");
  assert.equal(field.selectionEnd, expected.length, fixture.name + ": selection does not include the complete source");
  assert.match(env.elements.get("copy-status").textContent, manualMessage, fixture.name + ": manual instructions are missing");
}

async function checkFixture(fixture) {
  const expectedBytes = Buffer.from(fixture.base64, "base64");
  const expectedText = expectedBytes.toString("utf8");
  const pending = setup(fixture, "pending");
  pending.elements.get("copy-theme").click();
  pending.elements.get("copy-theme").click();
  await flush();
  assert.deepEqual(pending.state.calls, [expectedText], fixture.name + ": Clipboard receives changed source text");
  assert.doesNotMatch(pending.elements.get("copy-status").textContent, successMessage, fixture.name + ": success appeared before Clipboard resolved");
  pending.resolve();
  await flush();
  assert.match(pending.elements.get("copy-status").textContent, successMessage, fixture.name + ": resolved Clipboard did not report success");

  for (const mode of ["rejected", "absent"]) {
    const env = setup(fixture, mode);
    env.elements.get("copy-theme").click();
    await flush();
    assertManual(fixture, env);
    assert.equal(env.context.__nagameInstallProbe, undefined, fixture.name + ": theme source executed");
  }

  const manual = setup(fixture, "absent");
  manual.elements.get("select-theme").click();
  await flush();
  assertManual(fixture, manual);

  const save = setup(fixture, "absent");
  save.elements.get("save-theme").click();
  await flush();
  assert.equal(save.state.blobs.length, 1, fixture.name + ": saving did not create exactly one Blob");
  assert.equal(save.state.downloads.length, 1, fixture.name + ": saving did not trigger a download");
  assert.match(save.state.downloads[0].download, /\.html$/u, fixture.name + ": raw theme download has no HTML filename");
  assert.equal(save.state.downloads[0].href, "blob:nagame-test-1", fixture.name + ": download is not the generated Blob URL");
  assert.deepEqual(Buffer.from(await save.state.blobs[0].arrayBuffer()), expectedBytes, fixture.name + ": Blob bytes differ from the original source");
  assert.equal(save.context.__nagameInstallProbe, undefined, fixture.name + ": saved theme source executed");
  for (const callback of save.state.timers) callback();
}

(async () => {
  for (const fixture of input.cases) await checkFixture(fixture);
  process.stdout.write("OK: Clipboard resolution/rejection/absence, manual selection, inert payload and exact Blob bytes (" + input.cases.length + " fixtures)\n");
})().catch(error => {
  process.stderr.write(error.stack + "\n");
  process.exitCode = 1;
});

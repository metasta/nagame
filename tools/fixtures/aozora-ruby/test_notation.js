'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');

// Minimal DOM doubles exercise node creation and identity. Browser layout and
// HTML parsing are checked by preview.js in the generated real-theme page.
class Text {
  constructor(value, document) { this.nodeType = 3; this.nodeValue = value; this.ownerDocument = document; this.parentElement = null; }
  get textContent() { return this.nodeValue; }
  replaceWith(fragment) {
    const parent = this.parentElement;
    const index = parent.children.indexOf(this);
    parent.children.splice(index, 1, ...fragment.children);
    fragment.children.forEach(node => { node.parentElement = parent; });
    this.parentElement = null;
  }
}
class Element {
  constructor(tag, document, attrs = {}) { this.nodeType = tag === '#fragment' ? 11 : 1; this.tag = tag; this.ownerDocument = document; this.attrs = attrs; this.children = []; this.parentElement = null; }
  append(...nodes) { nodes.forEach(node => { this.children.push(node); node.parentElement = this; }); }
  get textContent() { return this.children.map(node => node.textContent).join(''); }
  matches(selector) {
    return selector.split(',').some(part => {
      if (part.startsWith('.')) return (this.attrs.class || '').split(' ').includes(part.slice(1));
      if (part === '[contenteditable]') return Object.hasOwn(this.attrs, 'contenteditable');
      return this.tag === part;
    });
  }
  closest(selector) { let node = this; while (node) { if (node.matches(selector)) return node; node = node.parentElement; } return null; }
  querySelectorAll(selector) {
    const result = [];
    const walk = node => node.children.forEach(child => { if (child.nodeType === 1) { if (child.matches(selector)) result.push(child); walk(child); } });
    walk(this); return result;
  }
}
class Document {
  constructor() { this.created = []; this.walkers = 0; }
  createTextNode(text) { return new Text(text, this); }
  createElement(tag) { this.created.push(tag); return new Element(tag, this); }
  createDocumentFragment() { return new Element('#fragment', this); }
  createTreeWalker(root, _what, filter) {
    this.walkers += 1;
    const nodes = [];
    const walk = node => node.children.forEach(child => { if (child.nodeType === 3) { if (filter.acceptNode(child) === 1) nodes.push(child); } else walk(child); });
    walk(root); let index = 0; return { nextNode: () => nodes[index++] || null };
  }
}
const context = { NodeFilter: { SHOW_TEXT: 4, FILTER_ACCEPT: 1, FILTER_REJECT: 2 } };
vm.createContext(context);
const { productionCode } = require('./aozora-ruby.js');
vm.runInContext(productionCode() + '\nglobalThis.productionRubyTest = aozoraRuby;', context);
const { parseNotation, convert } = context.productionRubyTest;
const plain = value => JSON.parse(JSON.stringify(value));
assert.deepEqual(plain(parseNotation('前｜山《やま》と｜HTML《エイチティーエムエル》後')), ['前', { base: '山', reading: 'やま' }, 'と', { base: 'HTML', reading: 'エイチティーエムエル' }, '後']);
assert.deepEqual(plain(parseNotation('｜春ABC《はるエービーシー》')), [{ base: '春ABC', reading: 'はるエービーシー' }]);
for (const value of ['作品《題》', '｜山《', '｜山', '｜《やま》', '｜山《》', '｜外《｜花《はな》》', '｜外｜花《はな》', '｜山《やま》》', '｜山\n《やま》', '｜山《や\nま》', '｜山\r《やま》', '｜山《や\rま》', '｜山\r\n《やま》', '｜山《やま》と｜花《']) assert.equal(parseNotation(value), null, value);
const document = new Document();
const text = value => document.createTextNode(value);
const element = (tag, children = [], attrs = {}) => { const result = new Element(tag, document, attrs); result.append(...children); return result; };
const serial = node => node.nodeType === 3 ? node.nodeValue : '<' + node.tag + '>' + node.children.map(serial).join('') + '</' + node.tag + '>';
const strong = element('strong', [text('｜花《はな》')]);
const link = element('a', [text('｜月《つき》')], { href: 'https://example.com/?q=｜月《つき》' });
const existing = element('ruby', [text('雨'), element('rt', [text('あめ')])]);
const code = element('code', [text('｜山《やま》')]);
const button = element('button', [text('｜山《やま》')]);
const textarea = element('textarea', [text('｜山《やま》')]);
const script = element('script', [text('｜山《やま》')]);
const edited = element('span', [text('｜山《やま》')], { contenteditable: '' });
const p = element('p', [strong, link, existing, code, button, textarea, script, edited, text('｜<img src=x onerror=alert(1)>《<b>はな</b>》')]);
const root = element('section', [p]);
const protectedNodes = [existing, code, button, textarea, script, edited];
const before = protectedNodes.map(serial);
const first = convert(root);
assert.equal(first.converted, 3);
assert.equal(first.changedParagraphs, 1);
assert.equal(root.children[0], p);
assert.equal(p.children[0], strong);
assert.equal(p.children[1], link);
assert.equal(link.attrs.href, 'https://example.com/?q=｜月《つき》');
assert.deepEqual(protectedNodes.map(serial), before);
assert.deepEqual(document.created, ['ruby', 'rt', 'ruby', 'rt', 'ruby', 'rt']);
assert.equal(p.querySelectorAll('img').length, 0);
const after = serial(root);
assert.equal(convert(root).converted, 0);
assert.equal(serial(root), after);
const broken = element('p', [text('｜山《やま》と｜花《')]);
const crossing = element('p', [text('｜月'), element('a', [text('の光')]), text('《つきのひかり》')]);
const splitA = element('p', [text('｜山')]);
const splitB = element('p', [text('《やま》')]);
const invalidRoot = element('section', [broken, crossing, splitA, splitB]);
const invalidBefore = serial(invalidRoot);
assert.equal(convert(invalidRoot).converted, 0);
assert.equal(serial(invalidRoot), invalidBefore);
const nestedSkip = element('pre', [element('p', [text('｜山《やま》')])]);
assert.equal(convert(nestedSkip).converted, 0);
const plainParagraph = element('p', [text('作品《題》はそのまま。')]);
const walkersBefore = document.walkers;
assert.equal(convert(plainParagraph).converted, 0);
assert.equal(document.walkers, walkersBefore, 'paragraph without explicit marker must skip parsing');
console.log('PASS: actual production functions; explicit grammar; incomplete/empty/nested/boundary rejection; links and protected-node identity; text-only HTML; idempotence');

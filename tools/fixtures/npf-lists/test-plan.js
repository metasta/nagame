// Pure planner checks; DOM identity and fallback checks run in the HTML fixture.
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const path = require('path');
const context = { document: { querySelectorAll: () => [] } };
vm.createContext(context);
vm.runInContext(fs.readFileSync(path.join(__dirname, 'restore.js'), 'utf8'), context);
const cases = JSON.parse(fs.readFileSync(path.join(__dirname, 'cases.json'), 'utf8'));
const actual = cases.find(item => item.id === 'actual');
const run = context.npfListRuns(actual.raw.content)[0];
const leaf = index => ({ index: index, children: [] });
const expected = [
  { tag: 'ul', items: [
    { index: 0, children: [{ tag: 'ol', items: [leaf(1), leaf(2)] }] },
    { index: 3, children: [{ tag: 'ul', items: [leaf(4)] }] }
  ] },
  { tag: 'ol', items: [leaf(5),
    { index: 6, children: [{ tag: 'ul', items: [leaf(7), leaf(8)] }] },leaf(9),leaf(10)] }
];
assert.strictEqual(JSON.stringify(context.npfListTree(run)), JSON.stringify(expected));
for (const levels of [[1], [0, 2], [0, 1, 0, 2], [0, 8], [0, -1]]) {
  assert.strictEqual(context.npfListTree(levels.map(level => ({ tag: 'ul', level: level }))), null);
}
const before = JSON.stringify(actual.raw);
context.npfListRuns(actual.raw.content);
context.npfListTree(run);
assert.strictEqual(JSON.stringify(actual.raw), before);
const special = cases.find(item => item.id === 'literal-link').raw;
assert.strictEqual(JSON.stringify(JSON.parse(decodeURIComponent(encodeURIComponent(JSON.stringify(special))))), JSON.stringify(special));
assert.strictEqual(context.npfListRuns([{ type: 'text', subtype: 'ordered-list-item', text: 'x', indent_level: '1' }]), null);
console.log('PASS: actual 11-item five-list tree, invalid levels/jumps, immutable metadata, literal URI roundtrip.');

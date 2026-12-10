/* Read the production function block for targeted Node tests; no converter copy. */
'use strict';
const fs = require('node:fs');
const path = require('node:path');
function productionCode(sourceRoot = path.resolve(__dirname, '../../..')) {
  const source = fs.readFileSync(path.join(sourceRoot, 'src/typesetting.js'), 'utf8');
  const begin = '  // nagame:aozora-ruby:start';
  const end = '  // nagame:aozora-ruby:end';
  const start = source.indexOf(begin);
  const finish = source.indexOf(end);
  if (start < 0 || finish <= start || source.indexOf(begin, start + begin.length) >= 0 ||
      source.indexOf(end, finish + end.length) >= 0) throw new Error('Missing or duplicated production ruby block');
  return source.slice(start + begin.length, finish);
}
module.exports = { productionCode };

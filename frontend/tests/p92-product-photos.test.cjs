// #92: katalog statis tidak boleh memakai placeholder atau SVG sebagai foto produk.
const assert = require('node:assert/strict');
const { test } = require('node:test');
const load = require('./helpers/load-source.cjs');

const { PRODUCTS } = load('data/products.js');

test('setiap produk statis memakai foto https nyata', () => {
  assert.equal(PRODUCTS.length, 20);
  for (const p of PRODUCTS) {
    assert.match(p.image, /^https:\/\//, p.id);
    assert.doesNotMatch(p.image, /\.svg|placeholder/i, p.id);
  }
});

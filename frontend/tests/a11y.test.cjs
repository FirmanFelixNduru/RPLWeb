const assert = require('node:assert/strict');
const { test } = require('node:test');
const React = require('react');
const { renderToStaticMarkup } = require('react-dom/server');
const load = require('./helpers/load-source.cjs');

// UI-10 (#32): nama aksesibel dan penanda posisi; markup komponen asli tanpa browser.
const link = { __esModule: true, default: ({ href, children, ...props }) => React.createElement('a', { href, ...props }, children) };
const { PRODUCTS } = load('data/products.js');

test('tombol Lihat Detail di kartu katalog memuat nama produk', () => {
  const ProductCard = load('components/catalog/ProductCard.js', {
    '@/context/CompareContext': { useCompare: () => ({ addToCompare() {}, isInCompare: () => false, openProductModal() {} }) },
  }).default;
  for (const product of PRODUCTS.slice(0, 3)) {
    const html = renderToStaticMarkup(React.createElement(ProductCard, { product }));
    const name = product.name.replace(/&/g, '&amp;');
    assert.match(html, new RegExp(`aria-label="Lihat detail: ${name}"[^>]*>.*?<span>Lihat Detail</span>`));
  }
});

test('link navbar yang aktif ditandai aria-current="page" di desktop dan menu mobile', () => {
  const Navbar = load('components/layout/Navbar.js', {
    react: { ...React, useState: () => [true, () => {}] },
    'next/link': link,
    'next/navigation': { usePathname: () => '/catalog' },
    '@/components/ui/ThemeToggle': { __esModule: true, default: () => null },
    '@/context/CompareContext': { useCompare: () => ({ compareList: [] }) },
  }).default;
  const html = renderToStaticMarkup(React.createElement(Navbar));
  const current = [...html.matchAll(/<a href="([^"]+)" aria-current="page"/g)].map((m) => m[1]);
  assert.deepEqual(current, ['/catalog', '/catalog']);
  assert.equal((html.match(/aria-current=/g) || []).length, 2);
});

test('stepper wizard menandai langkah aktif dan memberi label langkah untuk pembaca layar di mobile', () => {
  const WizardPage = load('app/wizard/page.js', {
    '@/lib/api': { scoreRecommendations: async () => [] },
  }).default;
  const html = renderToStaticMarkup(React.createElement(WizardPage));
  const steps = [...html.matchAll(/<div class="flex flex-col items-center relative z-10"( aria-current="step")?>/g)];
  assert.equal(steps.length, 4);
  assert.deepEqual(steps.map((m) => Boolean(m[1])), [true, false, false, false]);
  assert.equal((html.match(/<span class="sr-only sm:hidden">/g) || []).length, 4);
});

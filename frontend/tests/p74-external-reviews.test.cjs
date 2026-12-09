// #74: ulasan eksternal (kurasi, link-first). Tanpa browser dan tanpa jaringan.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const load = require('./helpers/load-source.cjs');
const createHarness = require('./helpers/hook-harness.cjs');
const { find, text } = createHarness;

const React = require('react');
// Harness hanya menelusuri elemen host; ReviewCard (komponen fungsi) dipanggil langsung agar anchor-nya ikut terbaca.
function expand(node) {
  if (!React.isValidElement(node)) return node;
  if (typeof node.type === 'function') return expand(node.type(node.props));
  const kids = React.Children.toArray(node.props.children).map(expand);
  return React.cloneElement(node, undefined, ...kids);
}
const plain = (value) => JSON.parse(JSON.stringify(value));
const G = { URL }; // load-source memakai konteks vm baru: sediakan global yang dipakai kode produksi
const lib = () => load('lib/externalReviews.js', {}, G);

const review = (over = {}) => ({
  id: 'rev-1', product_id: 'sm-001', platform: 'youtube', author: 'Jagat Review', title: 'Judul video',
  excerpt: 'Kutipan singkat.', sentiment: 'positive', language: 'id', published_at: '2024-02-09',
  source_url: 'https://www.youtube.com/watch?v=abc', captured_at: '2026-12-02', verified_by: 'api-check',
  source_type: 'video_review', ...over,
});

// Validasi tautan
test('#74 url: https + hostname persis di daftar domain diterima', () => {
  const { isSafeReviewUrl, ALLOWED_DOMAINS } = lib();
  for (const host of ALLOWED_DOMAINS) assert.equal(isSafeReviewUrl(`https://${host}/x?y=1`), true, host);
  assert.equal(isSafeReviewUrl('https://WWW.YouTube.com/watch?v=1'), true);
});

test('#74 url: skema selain https, host mirip, subdomain, userinfo, port, dan karakter berbahaya ditolak', () => {
  const { isSafeReviewUrl } = lib();
  const bad = [
    'http://www.youtube.com/x', 'javascript:alert(1)', 'data:text/html,x', '//www.youtube.com/x', '',
    'https://evil-youtube.com/x', 'https://youtube.com.evil.io/x', 'https://m.youtube.com/x',
    'https://user:pw@www.youtube.com/x', 'https://www.youtube.com@evil.io/x', 'https://www.youtube.com:8443/x',
    'https://www.youtube.com/a b', 'https://www.youtube.com/"x', 'https://www.youtube.com/<x>',
    'https://www.youtube.com\\@evil.io/', 'https://www.youtube.com/\u0000', `https://www.youtube.com/${'a'.repeat(600)}`,
    null, undefined, 42, {},
  ];
  for (const url of bad) assert.equal(isSafeReviewUrl(url), false, String(url));
});

test('#74 sanitizeReviews: membuang item tak lengkap, platform tak dikenal, atau tautan tidak aman', () => {
  const { sanitizeReviews } = lib();
  const list = [
    review({ id: 'ok' }),
    review({ id: 'http', source_url: 'http://www.youtube.com/x' }),
    review({ id: 'evil', source_url: 'https://evil.example/x' }),
    review({ id: 'plat', platform: 'myspace' }),
    review({ id: 'noauthor', author: '  ' }),
    review({ id: 'noexcerpt', excerpt: '' }),
    null, 'x',
  ];
  assert.deepEqual(plain(sanitizeReviews(list)).map((r) => r.id), ['ok']);
  for (const v of [null, undefined, {}, 'x']) assert.deepEqual(plain(sanitizeReviews(v)), []);
});

test('#74 label dan tanggal: platform, tipe sumber, format tanggal Indonesia, nilai tak valid aman', () => {
  const { platformLabel, sourceTypeLabel, formatReviewDate } = lib();
  assert.equal(platformLabel('gsmarena'), 'GSMArena');
  assert.equal(platformLabel('jagatreview'), 'Jagat Review');
  assert.equal(platformLabel('yangcanggih'), 'YangCanggih');
  assert.equal(platformLabel('nope'), 'Sumber lain');
  assert.equal(platformLabel('__proto__'), 'Sumber lain');
  assert.equal(sourceTypeLabel('video_review'), 'Ulasan video');
  assert.equal(sourceTypeLabel('editorial_review'), 'Ulasan editorial');
  assert.equal(sourceTypeLabel('x'), 'Ulasan');
  assert.equal(formatReviewDate('2024-02-09'), '9 Feb 2024');
  for (const v of ['', '2024-13-01', '2024-00-10', 'abc', null, undefined, 20240209]) assert.equal(formatReviewDate(v), '');
});

test('#74 ringkasan: maksimal 2 tautan, utamakan platform berbeda, hanya yang aman', () => {
  const { pickSummaryLinks } = lib();
  const list = [
    review({ id: 'y1' }), review({ id: 'y2' }),
    review({ id: 'g1', platform: 'gsmarena', source_url: 'https://www.gsmarena.com/a.php' }),
    review({ id: 'bad', platform: 'reddit', source_url: 'http://www.reddit.com/x' }),
  ];
  assert.deepEqual(plain(pickSummaryLinks(list)).map((r) => r.id), ['y1', 'g1']);
  assert.deepEqual(plain(pickSummaryLinks([list[0], list[1]])).map((r) => r.id), ['y1', 'y2']);
  assert.deepEqual(plain(pickSummaryLinks([list[3]])), []);
  assert.deepEqual(plain(pickSummaryLinks(list, 1)).map((r) => r.id), ['y1']);
  assert.deepEqual(plain(pickSummaryLinks(null)), []);
});

// Klien API
function apiWith(fetchImpl) {
  return load('lib/api.js', {}, { URL, fetch: fetchImpl, URLSearchParams, console: { warn() {}, error() {} }, process: { env: {} } });
}

test('#74 api: memanggil endpoint dengan filter dan hanya mengembalikan ulasan aman', async () => {
  const urls = [];
  const api = apiWith(async (url) => {
    urls.push(url);
    return { ok: true, status: 200, json: async () => [review({ id: 'a' }), review({ id: 'b', source_url: 'javascript:alert(1)' })] };
  });
  const result = plain(await api.getExternalReviews('sm 001/x', { platform: 'youtube', language: 'id', limit: 2 }));
  assert.equal(urls[0], 'http://localhost:8000/api/products/sm%20001%2Fx/external-reviews?platform=youtube&language=id&limit=2');
  assert.deepEqual(result.reviews.map((r) => r.id), ['a']);
  assert.equal(result.unavailable, false);
});

test('#74 api: HTTP error atau jaringan gagal -> unavailable, tanpa data karangan', async () => {
  for (const impl of [
    async () => ({ ok: false, status: 503, json: async () => ({}) }),
    async () => { throw new Error('offline'); },
    async () => ({ ok: true, status: 200, json: async () => { throw new Error('bad json'); } }),
  ]) {
    const result = plain(await apiWith(impl).getExternalReviews('sm-001'));
    assert.deepEqual(result, { reviews: [], unavailable: true });
  }
});

// Kartu di Detail Produk
const cardsWith = (hookResult, props = { productId: 'sm-001', productName: 'Galaxy S24 Ultra' }) => createHarness(
  'components/product/ExternalReviewCards.js',
  { '@/lib/useExternalReviews': { useExternalReviews: () => hookResult } }, G, props,
);

test('#74 kartu: tautan sumber memakai target=_blank, rel noopener noreferrer, dan href https persis', () => {
  const reviews = [review(), review({ id: 'g', platform: 'gsmarena', source_type: 'editorial_review', author: 'GSMArena Team',
    source_url: 'https://www.gsmarena.com/x-review-1.php', sentiment: 'mixed' })];
  const h = cardsWith({ status: 'ready', reviews });
  const anchors = find(expand(h.tree), (e) => e.type === 'a');
  assert.equal(anchors.length, 2);
  for (const [i, a] of anchors.entries()) {
    assert.equal(a.props.target, '_blank');
    assert.equal(a.props.rel, 'noopener noreferrer');
    assert.equal(a.props.href, reviews[i].source_url);
    assert.match(a.props['aria-label'], /buka sumber asli di tab baru/);
  }
});

test('#74 kartu: badge platform, label source_type, penulis, tanggal, dan petunjuk klik tampil', () => {
  const h = cardsWith({ status: 'ready', reviews: [review()] });
  const all = text(expand(h.tree));
  for (const needle of ['Review Nyata & Sumber Platform', 'YouTube', 'Ulasan video', 'Jagat Review', '9 Feb 2024',
    'Baca di YouTube', 'Tautan dicek 2 Des 2026', 'Cenderung positif', 'Klik kartu untuk membuka sumber aslinya']) {
    assert.ok(all.includes(needle), needle);
  }
});

test('#74 kartu: kondisi loading, tidak tersedia, dan kosong punya pesan sendiri', () => {
  assert.match(text(cardsWith({ status: 'loading', reviews: [] }).tree), /Memuat ulasan/);
  assert.match(text(cardsWith({ status: 'unavailable', reviews: [] }).tree), /belum bisa dimuat/);
  assert.match(text(cardsWith({ status: 'ready', reviews: [] }).tree), /Belum ada ulasan platform/);
  assert.equal(find(cardsWith({ status: 'unavailable', reviews: [] }).tree, (e) => e.type === 'a').length, 0);
});

test('#74 kartu: teks ulasan dirender sebagai teks (tanpa HTML mentah)', () => {
  const evil = review({ excerpt: '<img src=x onerror=alert(1)>', author: '<b>x</b>' });
  const h = cardsWith({ status: 'ready', reviews: [evil] });
  const tree = expand(h.tree);
  assert.ok(text(tree).includes('<img src=x onerror=alert(1)>'));
  assert.equal(find(tree, (e) => e.type === 'img').length, 0);
  assert.equal(find(tree, (e) => e.props && e.props.dangerouslySetInnerHTML).length, 0);
});

test('#74 sumber: komponen ulasan tidak memakai dangerouslySetInnerHTML', () => {
  const root = path.resolve(__dirname, '../src');
  for (const file of ['components/product/ExternalReviewCards.js', 'components/compare/ReviewLinksSummary.js',
    'lib/externalReviews.js', 'lib/useExternalReviews.js']) {
    assert.ok(!fs.readFileSync(path.join(root, file), 'utf8').includes('dangerouslySetInnerHTML'), file);
  }
});

// Ringkasan di Perbandingan
test('#74 ringkasan perbandingan: maksimal 2 tautan aman per produk, di tab baru', () => {
  const { ProductReviewLinks } = load('components/compare/ReviewLinksSummary.js', {
    '@/lib/useExternalReviews': { useExternalReviews: () => ({ status: 'ready', reviews: [
      review({ id: 'a' }), review({ id: 'b' }),
      review({ id: 'c', platform: 'gsmarena', source_url: 'https://www.gsmarena.com/c.php' }), review({ id: 'd' }),
    ] }) },
  }, G);
  const tree = ProductReviewLinks({ product: { id: 'sm-001', name: 'Galaxy S24 Ultra' } });
  const anchors = find(tree, (e) => e.type === 'a');
  assert.equal(anchors.length, 2);
  assert.deepEqual(anchors.map((a) => a.props.href), ['https://www.youtube.com/watch?v=abc', 'https://www.gsmarena.com/c.php']);
  for (const a of anchors) {
    assert.equal(a.props.target, '_blank');
    assert.equal(a.props.rel, 'noopener noreferrer');
  }
  assert.ok(text(tree).includes('Galaxy S24 Ultra'));
});

test('#74 ringkasan perbandingan: kosong dan gagal punya pesan; bagian tersembunyi bila <2 produk', () => {
  const mod = (result) => load('components/compare/ReviewLinksSummary.js', {
    '@/lib/useExternalReviews': { useExternalReviews: () => result },
  }, G);
  const product = { id: 'sm-001', name: 'A' };
  assert.match(text(mod({ status: 'ready', reviews: [] }).ProductReviewLinks({ product })), /Belum ada ulasan terverifikasi/);
  assert.match(text(mod({ status: 'unavailable', reviews: [] }).ProductReviewLinks({ product })), /belum bisa dimuat/);
  const Summary = mod({ status: 'ready', reviews: [] }).default;
  assert.equal(Summary({ products: [product] }), null);
  assert.equal(Summary({ products: null }), null);
  assert.ok(Summary({ products: [product, { id: 'sm-002', name: 'B' }] }));
});

// Hook (lewat kartu, dengan API dimock)
test('#74 hook: loading -> ready dan gagal -> unavailable', async () => {
  const calls = [];
  const pending = [];
  const api = { getExternalReviews: (id, opts) => { calls.push([id, opts]); return new Promise((resolve) => pending.push(resolve)); } };
  const h = createHarness('components/product/ExternalReviewCards.js', { '@/lib/api': api }, G, { productId: 'sm-001' });
  assert.match(text(h.tree), /Memuat ulasan/);
  assert.deepEqual(plain(calls[0]), ['sm-001', { limit: 10 }]);
  pending[0]({ reviews: [review()], unavailable: false });
  assert.equal(find(expand(await h.settle()), (e) => e.type === 'a').length, 1);
  h.unmount();

  const failing = createHarness('components/product/ExternalReviewCards.js',
    { '@/lib/api': { getExternalReviews: async () => ({ reviews: [], unavailable: true }) } }, G, { productId: 'sm-002' });
  assert.match(text(await failing.settle()), /belum bisa dimuat/);
  failing.unmount();
});

// #80: domain artikel lokal ditambahkan ke whitelist (tetap ketat)
test('#80 url: jagatreview.com dan yangcanggih.com diterima, mirip/subdomain lain ditolak', () => {
  const { isSafeReviewUrl, sanitizeReviews } = lib();
  for (const url of ['https://www.jagatreview.com/2025/01/review-x/', 'https://jagatreview.com/a', 'https://www.yangcanggih.com/review/x', 'https://yangcanggih.com/a']) {
    assert.equal(isSafeReviewUrl(url), true, url);
  }
  for (const url of ['http://www.jagatreview.com/a', 'https://evil.jagatreview.com/a', 'https://jagatreview.com.evil.io/a',
    'https://m.yangcanggih.com/a', 'https://www.jagatreview.com:444/a', 'https://user@www.yangcanggih.com/a']) {
    assert.equal(isSafeReviewUrl(url), false, url);
  }
  const kept = sanitizeReviews([review({ id: 'j', platform: 'jagatreview', source_url: 'https://www.jagatreview.com/x', source_type: 'editorial_review' })]);
  assert.equal(kept.length, 1);
});

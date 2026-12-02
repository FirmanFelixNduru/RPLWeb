// P13 #60: bagikan perbandingan lewat tautan /compare?ids=... Tanpa browser.
const assert = require('node:assert/strict');
const { test } = require('node:test');
const load = require('./helpers/load-source.cjs');
const createHarness = require('./helpers/hook-harness.cjs');
const { find, text } = createHarness;

const KNOWN = ['sm-001', 'sm-002', 'sm-003', 'sm-004', 'sm-005', 'lp-001'];
const plain = (value) => JSON.parse(JSON.stringify(value)); // objek lintas realm vm -> objek biasa
const lib = () => load('lib/compareLink.js');

// Fungsi murni
test('P13 #60 parse: ID valid dibaca berurutan, urutan kolom = urutan ID', () => {
  const r = plain(lib().parseCompareIds('sm-004,sm-001', KNOWN));
  assert.deepEqual(r, { ids: ['sm-004', 'sm-001'], unknown: [], duplicates: [], trimmed: [] });
});

test('P13 #60 parse: duplikat diabaikan dan kemunculan pertama dipertahankan', () => {
  const r = plain(lib().parseCompareIds('sm-001,sm-002,sm-001,sm-001', KNOWN));
  assert.deepEqual(r.ids, ['sm-001', 'sm-002']);
  assert.deepEqual(r.duplicates, ['sm-001', 'sm-001']);
});

test('P13 #60 parse: ID tidak dikenal diabaikan dan dilaporkan', () => {
  const r = plain(lib().parseCompareIds('sm-001,zzz-9,sm-002,<script>', KNOWN));
  assert.deepEqual(r.ids, ['sm-001', 'sm-002']);
  assert.deepEqual(r.unknown, ['zzz-9', '<script>']);
});

test('P13 #60 parse: lebih dari 4 ID valid dipotong, ID tidak dikenal tidak memakai kuota', () => {
  const r = plain(lib().parseCompareIds('sm-001,x1,sm-002,sm-003,sm-004,sm-005,lp-001', KNOWN));
  assert.deepEqual(r.ids, ['sm-001', 'sm-002', 'sm-003', 'sm-004']);
  assert.deepEqual(r.trimmed, ['sm-005', 'lp-001']);
  assert.deepEqual(r.unknown, ['x1']);
});

test('P13 #60 parse: spasi, koma berlebih, string kosong, dan bukan string aman', () => {
  const { parseCompareIds } = lib();
  assert.deepEqual(plain(parseCompareIds(' sm-001 , ,,sm-002,', KNOWN).ids), ['sm-001', 'sm-002']);
  for (const raw of ['', ',,,', null, undefined, 42]) assert.deepEqual(plain(parseCompareIds(raw, KNOWN).ids), []);
});

test('P13 #60 serialize/buildCompareUrl: koma tidak di-encode, round trip dengan parse', () => {
  const { serializeCompareIds, buildCompareUrl, parseCompareIds } = lib();
  assert.equal(serializeCompareIds(['sm-001', 'sm-004']), 'sm-001,sm-004');
  assert.equal(buildCompareUrl('https://comparebuy-livid.vercel.app', ['sm-001', 'sm-004']), 'https://comparebuy-livid.vercel.app/compare?ids=sm-001,sm-004');
  assert.equal(serializeCompareIds(['a b']), 'a%20b');
  assert.deepEqual(plain(parseCompareIds(serializeCompareIds(['sm-003', 'sm-001']), KNOWN).ids), ['sm-003', 'sm-001']);
});

test('P13 #60 describeCompareLinkIssues: jumlah dan panjang ID dari URL dibatasi', () => {
  const { describeCompareLinkIssues } = lib();
  const long = 'x'.repeat(200);
  const msg = describeCompareLinkIssues({ unknown: ['a', 'b', 'c', 'd', 'e'], duplicates: [long], trimmed: [] });
  assert.match(msg, /ID tidak dikenal diabaikan: a, b, c dan 2 lainnya\./);
  assert.match(msg, /ID ganda diabaikan: x{20}…\./);
  assert.ok(msg.length < 120, 'pesan tidak boleh memuat teks URL tanpa batas');
  assert.doesNotMatch(msg, /x{21}/);
});

test('P13 #60 describeCompareLinkIssues: pesan jelas hanya bila ada yang diabaikan', () => {
  const { describeCompareLinkIssues } = lib();
  assert.equal(describeCompareLinkIssues({ unknown: [], duplicates: [], trimmed: [] }), '');
  const msg = describeCompareLinkIssues({ unknown: ['zzz'], duplicates: ['sm-001', 'sm-001'], trimmed: ['sm-005'] });
  assert.match(msg, /ID tidak dikenal diabaikan: zzz\./);
  assert.match(msg, /ID ganda diabaikan: sm-001\./);
  assert.match(msg, /Maksimal 4 produk, sm-005 tidak dimuat\./);
});

// Halaman compare
const dock = [{ id: 'lp-001', name: 'Dock A' }, { id: 'lp-002', name: 'Dock B' }];
function openPage({ search = '', clipboard, list = dock } = {}) {
  const calls = [];
  const replaced = [];
  const h = createHarness('app/compare/page.js', {
    '@/context/CompareContext': { useCompare: () => ({ compareList: list, clearCompare() {}, addToCompare() {} }) },
    '@/lib/api': { compareProducts: async (ids) => { calls.push([...ids]); return { products: ids.map((id) => ({ id })), highlights: [], source: 'api' }; } },
    '@/components/compare/ComparisonMatrix': { __esModule: true, default: () => null },
  }, {
    window: { location: { search, origin: 'https://cb.test' }, history: { replaceState: (...args) => replaced.push(args) } },
    navigator: { clipboard }, URLSearchParams, queueMicrotask, console: { error() {} },
  });
  return { h, calls, replaced };
}
const byText = (tree, type, needle) => find(tree, (e) => e.type === type && text(e).includes(needle))[0];
const statusText = (tree) => find(tree, (e) => e.props.role === 'status').map(text).join(' | ');

test('P13 #60 halaman: membuka ?ids= memuat matriks dengan urutan ID, tanpa menimpa dock', async () => {
  const { h, calls } = openPage({ search: '?ids=sm-004,sm-001' });
  await h.settle();
  await h.settle();
  assert.deepEqual(calls.map((ids) => ids.join(',')), ['sm-004,sm-001'], 'tidak ada request sia-sia untuk isi dock');
  assert.match(statusText(h.tree), /Menampilkan 2 produk dari tautan\./);
  assert.ok(byText(h.tree, 'button', 'Kembali ke dock saya'));
  assert.equal(byText(h.tree, 'button', 'Kosongkan Matriks'), undefined, 'aksi dock disembunyikan saat melihat tautan');
});

test('P13 #60 halaman: ID tidak dikenal, ganda, dan lebih dari 4 diabaikan dengan pesan jelas', async () => {
  const { h, calls } = openPage({ search: '?ids=sm-001,zzz,sm-001,sm-002,sm-003,sm-004,sm-005' });
  await h.settle();
  await h.settle();
  assert.deepEqual(calls.at(-1), ['sm-001', 'sm-002', 'sm-003', 'sm-004']);
  const status = statusText(h.tree);
  assert.match(status, /ID tidak dikenal diabaikan: zzz/);
  assert.match(status, /ID ganda diabaikan: sm-001/);
  assert.match(status, /sm-005 tidak dimuat/);
});

test('P13 #60 halaman: kurang dari 2 ID valid menampilkan pesan error dan tetap memakai dock', async () => {
  const { h, calls } = openPage({ search: '?ids=sm-001,zzz' });
  await h.settle();
  await h.settle();
  assert.match(text(find(h.tree, (e) => e.props.role === 'alert')[0]), /minimal 2 produk yang valid.*ID tidak dikenal diabaikan: zzz/);
  assert.deepEqual(calls.at(-1), ['lp-001', 'lp-002']);
});

test('P13 #60 halaman: tanpa ?ids= perilaku dock tidak berubah dan tidak ada banner tautan', async () => {
  const { h, calls } = openPage({ search: '' });
  await h.settle();
  assert.deepEqual(calls.at(-1), ['lp-001', 'lp-002']);
  assert.equal(statusText(h.tree), '');
  assert.ok(byText(h.tree, 'button', 'Kosongkan Matriks'));
});

test('P13 #60 halaman: Kembali ke dock saya menutup tampilan tautan dan membersihkan URL', async () => {
  const { h, calls, replaced } = openPage({ search: '?ids=sm-004,sm-001' });
  await h.settle();
  await h.settle();
  byText(h.tree, 'button', 'Kembali ke dock saya').props.onClick();
  await h.settle();
  await h.settle();
  assert.deepEqual(replaced[0].slice(2), ['/compare']);
  assert.deepEqual(calls.at(-1), ['lp-001', 'lp-002']);
  assert.equal(statusText(h.tree), '');
});

test('P13 #60 halaman: Salin tautan menyalin URL mutlak berurutan dan mengumumkan "Tautan disalin"', async () => {
  let written;
  const { h } = openPage({ search: '?ids=sm-004,sm-001', clipboard: { writeText: async (v) => { written = v; } } });
  await h.settle();
  await h.settle();
  await byText(h.tree, 'button', 'Salin tautan').props.onClick();
  await h.settle();
  assert.equal(written, 'https://cb.test/compare?ids=sm-004,sm-001');
  const live = find(h.tree, (e) => e.props['aria-live'] === 'polite')[0];
  assert.equal(text(live), 'Tautan disalin');
});

test('P13 #60 halaman: Salin tautan dari dock memakai ID dock', async () => {
  let written;
  const { h } = openPage({ clipboard: { writeText: async (v) => { written = v; } } });
  await h.settle();
  await byText(h.tree, 'button', 'Salin tautan').props.onClick();
  assert.equal(written, 'https://cb.test/compare?ids=lp-001,lp-002');
});

test('P13 #60 halaman: bila Clipboard API gagal, tautan tampil di kolom yang bisa dipilih', async () => {
  for (const clipboard of [{ writeText: async () => { throw new Error('denied'); } }, undefined]) {
    const { h } = openPage({ clipboard });
    await h.settle();
    await byText(h.tree, 'button', 'Salin tautan').props.onClick();
    await h.settle();
    const input = find(h.tree, (e) => e.type === 'input' && e.props.readOnly)[0];
    assert.equal(input.props.value, 'https://cb.test/compare?ids=lp-001,lp-002');
    assert.match(text(find(h.tree, (e) => e.props['aria-live'] === 'polite')[0]), /Clipboard tidak tersedia/);
  }
});

test('P13 #60 halaman: tombol Salin tautan tidak muncul bila produk kurang dari 2', async () => {
  const { h } = openPage({ list: [dock[0]] });
  await h.settle();
  assert.equal(byText(h.tree, 'button', 'Salin tautan'), undefined);
});

test('P13 #60 halaman: tampilan tautan hanya-baca dan memuat satu request meski dock sudah berisi', async () => {
  const { h, calls } = openPage({ search: '?ids=sm-004,sm-001' });
  const matrix = () => find(h.tree, (e) => e.props.highlights !== undefined)[0];
  await h.settle();
  await h.settle();
  assert.equal(matrix().props.readOnly, true);
  assert.equal(calls.length, 1);
  byText(h.tree, 'button', 'Kembali ke dock saya').props.onClick();
  await h.settle();
  await h.settle();
  assert.equal(matrix().props.readOnly, false, 'dock sendiri tetap bisa diedit');
});

test('P13 #60 halaman: tanpa ?ids= request dock tetap tepat satu kali', async () => {
  const { h, calls } = openPage({ search: '' });
  await h.settle();
  await h.settle();
  assert.equal(calls.length, 1);
});

// ComparisonMatrix: tombol hapus menyentuh dock pengunjung, jadi harus hilang di tampilan tautan.
function renderMatrix(readOnly) {
  const { PRODUCTS } = load('data/products.js');
  const removed = [];
  const h = createHarness('components/compare/ComparisonMatrix.js', {
    '@/context/CompareContext': { useCompare: () => ({ removeFromCompare: (id) => removed.push(id), openProductModal() {} }) },
  }, {}, { products: PRODUCTS.slice(0, 2), highlights: [], readOnly });
  return { removeButtons: find(h.tree, (e) => e.type === 'button' && e.props.title === 'Hapus dari perbandingan'), removed };
}

test('P13 #60 matriks: tombol hapus tampil secara default dan memanggil removeFromCompare', () => {
  const { removeButtons, removed } = renderMatrix(false);
  assert.equal(removeButtons.length, 2);
  removeButtons[0].props.onClick();
  assert.equal(removed.length, 1);
});

test('P13 #60 matriks: mode readOnly menyembunyikan semua tombol hapus', () => {
  assert.equal(renderMatrix(true).removeButtons.length, 0);
});

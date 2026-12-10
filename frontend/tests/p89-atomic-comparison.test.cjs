// #89: Keunggulan Utama, bar skor sektor, matriks atomik, dan toggle "Hanya Perbedaan".
const assert = require('node:assert/strict');
const { test } = require('node:test');
const React = require('react');
const { renderToStaticMarkup } = require('react-dom/server');
const load = require('./helpers/load-source.cjs');
const createHarness = require('./helpers/hook-harness.cjs');
const { find } = createHarness;

const overrides = {
  react: React,
  'next/link': ({ children, ...props }) => React.createElement('a', props, children),
  '@/context/CompareContext': { useCompare: () => ({ removeFromCompare() {}, openProductModal() {} }) },
};
const { react: _unused, ...overridesWithoutReact } = overrides;
const Matrix = load('components/compare/ComparisonMatrix.js', overrides).default;

const product = (id, name) => ({
  id, name, brand: 'Merek', category: 'smartphone', price: 10000000, image: '/x.svg', specs: {},
  warranty: { duration_months: 12 }, score_performance: 90, score_camera: 80, score_battery: 80,
  score_display: 80, score_build_quality: 80, score_value: 80, score_audio: 80, score_software: 80,
});
const products = [product('a', 'Ponsel A'), product('b', 'Ponsel B')];
const cell = (display_value, extra = {}) => ({ display_value, sub_label: null, delta_text: null, is_winner: false, ...extra });
const specSections = [{
  id: 'performance', title: 'Performa & Memori', icon: 'cpu', diff_count: 1,
  rows: [
    { key: 'gpu', label: 'GPU', status: 'same', is_different: false, winner_ids: [],
      cells: { a: cell('Adreno 750'), b: cell('Adreno 750', { sub_label: '1 GHz' }) } },
    { key: 'ram_gb', label: 'RAM (Dasar)', status: 'winner', is_different: true, winner_ids: ['a'],
      cells: { a: cell('16 GB', { is_winner: true, delta_text: '+4 GB' }), b: cell('12 GB') } },
  ],
}];
const keyDifferences = [
  { product_id: 'a', product_name: 'Ponsel A', advantages: [{ spec_key: 'ram_gb', headline: 'RAM lebih besar', delta_badge: '+4 GB' }] },
  { product_id: 'b', product_name: 'Ponsel B', advantages: [] },
];
const sectorComparison = [
  { dimension: 'software', label: 'Software & Update', applicable: true, scores: { a: 78, b: 88 }, winner_ids: ['b'], is_tie: false, delta: 10 },
  { dimension: 'audio', label: 'Audio', applicable: true, scores: { a: 80, b: 80 }, winner_ids: ['a', 'b'], is_tie: true, delta: 0 },
  { dimension: 'camera', label: 'Kamera Tersembunyi', applicable: false, scores: { a: null, b: null }, winner_ids: [], is_tie: false, delta: 0 },
];
const props = { products, specSections, keyDifferences, sectorComparison, isSameCategory: true };
const html = (extra = {}) => renderToStaticMarkup(React.createElement(Matrix, { ...props, ...extra }));

test('#89 panel keunggulan, bar sektor, dan baris atomik dirender', () => {
  const body = html();
  assert.match(body, /Mengapa pilih Ponsel A\?/);
  assert.match(body, /RAM lebih besar/);
  assert.match(body, /Skor Per Sektor/);
  assert.match(body, /Ponsel B unggul 1 sektor/);
  assert.match(body, /\+10 poin/);
  assert.doesNotMatch(body, /Kamera Tersembunyi/);
  assert.match(body, /Unggul · \+4 GB/);
  assert.match(body, /1 GHz/);
  assert.equal((body.match(/>Setara</g) || []).length, 2, 'satu di baris GPU, satu di sektor seri');
  assert.doesNotMatch(body, /Spesifikasi Teknis &amp; Fitur|Penilaian 8 Sektor/);
});

test('#89 toggle Hanya Perbedaan default OFF lalu menyaring baris setara', () => {
  assert.match(html(), /aria-checked="false"/);
  assert.match(html(), /Hanya Perbedaan \(1\/2\)/);

  const harness = createHarness('components/compare/ComparisonMatrix.js', overridesWithoutReact, { console }, props);
  const toggle = () => find(harness.tree, (node) => node.props.role === 'switch')[0];
  const rows = () => find(harness.tree, (node) => node.type?.name === 'AtomicSpecRows')[0];
  assert.equal(toggle().props['aria-checked'], false);
  assert.equal(rows().props.differencesOnly, false);
  toggle().props.onClick();
  harness.render();
  assert.equal(toggle().props['aria-checked'], true);
  assert.equal(rows().props.differencesOnly, true);

  const AtomicSpecRows = load('components/compare/AtomicSpecRows.js', { react: React }).default;
  const filtered = renderToStaticMarkup(React.createElement('table', null, React.createElement('tbody', null,
    React.createElement(AtomicSpecRows, { sections: specSections, products, differencesOnly: true }))));
  assert.match(filtered, /RAM \(Dasar\)/);
  assert.doesNotMatch(filtered, /Adreno 750/);
});

test('#89 tanpa spec_sections tampilan lama tetap dipakai', () => {
  const body = html({ specSections: [], keyDifferences: [], sectorComparison: [] });
  assert.match(body, /Penilaian 8 Sektor Kinerja/);
  assert.match(body, /Spesifikasi Teknis &amp; Fitur/);
  assert.doesNotMatch(body, /Hanya Perbedaan|Keunggulan Utama/);
});

test('#89 lintas kategori tidak menampilkan Keunggulan Utama', () => {
  assert.doesNotMatch(html({ isSameCategory: false }), /Keunggulan Utama/);
});

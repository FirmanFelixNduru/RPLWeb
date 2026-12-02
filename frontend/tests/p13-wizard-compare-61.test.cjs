// P13 #61: "Salin hasil" wizard. Tanpa browser; hook dibuat minimal.
const assert = require('node:assert/strict');
const { test } = require('node:test');
const React = require('react');
const load = require('./helpers/load-source.cjs');

const product = (id, name, price) => ({ id, name, price, brand: 'Acme', category: 'tws' });
const result = (rank, name, price, total_score) => ({ rank, product: product(`p${rank}`, name, price), total_score, budget_fit: 'within' });
const results = [
  result(1, 'Alpha Buds', 1299000, 91.26),
  result(2, 'Beta Buds', 349000, 84),
  result(3, 'Gamma Buds', 2500000, 77.5),
  result(4, 'Delta Buds', 99000, 60),
];
const input = { category: 'tws', budgetMin: 1000000, budgetMax: 2500000, scenarios: ['Kerja & Rapat Online', 'Musik / Audiophile'], results };

test('P13 #61: ringkasan memuat kategori, budget, skenario, dan 3 peringkat teratas', () => {
  const { buildResultsText } = load('lib/wizardSummary.js');
  assert.equal(buildResultsText(input), [
    'CompareBuy - Hasil Rekomendasi Wizard',
    'Kategori: TWS / Audio',
    'Budget: Rp 1.000.000 - Rp 2.500.000',
    'Skenario: Kerja & Rapat Online, Musik / Audiophile',
    '',
    'Peringkat teratas (3):',
    '1. Alpha Buds - Rp 1.299.000 - Skor 91.3/100',
    '2. Beta Buds - Rp 349.000 - Skor 84/100',
    '3. Gamma Buds - Rp 2.500.000 - Skor 77.5/100',
  ].join('\n'));
});

test('P13 #61: harga memakai format rupiah id-ID dengan pemisah titik', () => {
  const { formatRupiah } = load('lib/wizardSummary.js');
  assert.equal(formatRupiah(0), 'Rp 0');
  assert.equal(formatRupiah(349000), 'Rp 349.000');
  assert.equal(formatRupiah(21999000), 'Rp 21.999.000');
  assert.equal(formatRupiah(undefined), 'Rp 0');
  assert.equal(formatRupiah('abc'), 'Rp 0');
});

test('P13 #61: urutan peringkat mengikuti rank, bukan urutan array', () => {
  const { buildResultsText } = load('lib/wizardSummary.js');
  const shuffled = [results[2], results[0], results[3], results[1]];
  const lines = buildResultsText({ ...input, results: shuffled }).split('\n').slice(-3);
  assert.deepEqual(lines.map((l) => l.split(' - ')[0]), ['1. Alpha Buds', '2. Beta Buds', '3. Gamma Buds']);
});

test('P13 #61: data kurang dari tiga tetap benar dan tidak memotong peringkat', () => {
  const { buildResultsText } = load('lib/wizardSummary.js');
  const text = buildResultsText({ ...input, results: results.slice(0, 1) });
  assert.match(text, /Peringkat teratas \(1\):\n1\. Alpha Buds - Rp 1\.299\.000 - Skor 91\.3\/100$/);
});

test('P13 #61: data kosong, skenario kosong, dan input tidak ada tidak melempar error', () => {
  const { buildResultsText } = load('lib/wizardSummary.js');
  const empty = buildResultsText({ ...input, scenarios: [], results: [] });
  assert.match(empty, /Skenario: -\n/);
  assert.match(empty, /Belum ada rekomendasi yang cocok dengan kriteria ini\.$/);
  assert.doesNotMatch(empty, /Peringkat teratas/);
  assert.match(buildResultsText(), /Kategori: -/);
  assert.match(buildResultsText({ results: [null, {}, { rank: 1 }] }), /Belum ada rekomendasi/);
});

// Perilaku komponen: render WizardResults dengan hook minimal.
function renderResults(clipboard) {
  const states = [];
  const effects = [];
  let cursor = 0;
  let effectCursor = 0;
  const refs = [];
  let refCursor = 0;
  const mockReact = {
    ...React,
    useState(initial) {
      const i = cursor++;
      if (states.length <= i) states[i] = initial;
      return [states[i], (v) => { states[i] = v; }];
    },
    useRef(initial) {
      const i = refCursor++;
      if (!refs[i]) refs[i] = { current: initial };
      return refs[i];
    },
    useEffect(fn) { effects[effectCursor++] = fn; },
  };
  const WizardResults = load('components/wizard/WizardResults.js', {
    react: mockReact,
    '@/context/CompareContext': { useCompare: () => ({ addToCompare() {}, isInCompare: () => false, openProductModal() {} }) },
  }, { navigator: { clipboard } }).default;
  const render = () => {
    cursor = 0; effectCursor = 0; refCursor = 0;
    return WizardResults({
      results, onReset() {},
      wizardInput: { category: 'tws', budget_min: 1000000, budget_max: 2500000, scenarios: ['au_rapat', 'au_musik'], priorities: {} },
    });
  };
  return { render };
}

function find(node, predicate) {
  if (!React.isValidElement(node)) return [];
  return [...(predicate(node) ? [node] : []), ...React.Children.toArray(node.props.children).flatMap((c) => find(c, predicate))];
}
const text = (node) => React.Children.toArray(node.props.children).map((c) => (React.isValidElement(c) ? text(c) : String(c))).join('');
const copyButton = (tree) => find(tree, (e) => e.type === 'button' && text(e).includes('Salin hasil'))[0];
const statusRegion = (tree) => find(tree, (e) => e.type === 'p' && e.props.role === 'status')[0];

test('P13 #61: tombol Salin hasil menulis ringkasan ke clipboard dan mengumumkan lewat aria-live', async () => {
  let written = null;
  const { render } = renderResults({ writeText: async (value) => { written = value; } });
  let tree = render();
  assert.ok(copyButton(tree), 'tombol Salin hasil harus ada');
  assert.equal(statusRegion(tree).props['aria-live'], 'polite');
  assert.equal(text(statusRegion(tree)), '');
  await copyButton(tree).props.onClick();
  tree = render();
  assert.match(written, /Skenario: Kerja & Rapat Online, Musik \/ Audiophile/);
  assert.match(written, /1\. Alpha Buds - Rp 1\.299\.000 - Skor 91\.3\/100/);
  assert.equal(text(statusRegion(tree)), 'Hasil disalin ke clipboard.');
  assert.equal(find(tree, (e) => e.type === 'textarea').length, 0);
});

test('P13 #61: bila Clipboard API gagal, teks tampil di area yang bisa dipilih dan diumumkan', async () => {
  for (const clipboard of [{ writeText: async () => { throw new Error('denied'); } }, undefined]) {
    const { render } = renderResults(clipboard);
    let tree = render();
    await copyButton(tree).props.onClick();
    tree = render();
    const area = find(tree, (e) => e.type === 'textarea')[0];
    assert.ok(area, 'area teks cadangan harus tampil');
    assert.equal(area.props.readOnly, true);
    assert.match(area.props.value, /3\. Gamma Buds - Rp 2\.500\.000 - Skor 77\.5\/100/);
    assert.match(text(statusRegion(tree)), /Clipboard tidak tersedia/);
  }
});

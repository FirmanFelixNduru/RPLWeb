// P13 #58: hasil fallback lokal harus bertanda dan terlihat; 4xx nyata tidak diam-diam jadi fallback.
const assert = require('node:assert/strict');
const { test } = require('node:test');
const load = require('./helpers/load-source.cjs');
const createHarness = require('./helpers/hook-harness.cjs');
const { find, text } = createHarness;

const ok = (body) => ({ ok: true, status: 200, json: async () => body });
const failing = (status) => ({ ok: false, status, json: async () => ({ detail: 'x' }) });
const api = (fetchImpl) => load('lib/api.js', {}, { process: { env: {} }, fetch: fetchImpl, console: { warn() {} } });
const offline = async () => { throw new Error('offline'); };

const wizardInput = { category: 'tws', budget_min: 300000, budget_max: 1000000, scenarios: ['gaming'], priorities: {} };

// api.js
test('P13 #58 api: scoreRecommendations menandai hasil hitungan lokal dengan source fallback', async () => {
  const res = await api(offline).scoreRecommendations(wizardInput);
  assert.equal(res.source, 'fallback');
  assert.ok(res.results.length > 0);
});

test('P13 #58 api: scoreRecommendations dari server bertanda source api dan isinya utuh', async () => {
  const body = { results: [{ rank: 1 }], total_products_evaluated: 1 };
  const res = await api(async () => ok(body)).scoreRecommendations(wizardInput);
  assert.equal(JSON.stringify(res), JSON.stringify({ ...body, source: 'api' })); // objek lintas realm vm: bandingkan lewat JSON
});

test('P13 #58 api: compareProducts menandai fallback, urutan kolom (#12) tetap mengikuti ID', async () => {
  const res = await api(offline).compareProducts(['sm-002', 'sm-001']);
  assert.equal(res.source, 'fallback');
  assert.equal(res.products.map((p) => p.id).join(','), 'sm-002,sm-001');
});

test('P13 #58 api: compareProducts dari server bertanda source api', async () => {
  const res = await api(async () => ok({ products: [{ id: 'a' }], highlights: [] })).compareProducts(['a', 'b']);
  assert.equal(res.source, 'api');
  assert.equal(res.products[0].id, 'a');
});

for (const status of [400, 422]) {
  test(`P13 #58 api: respons ${status} ditolak (error bernomor status), bukan diganti fallback`, async () => {
    const client = api(async () => failing(status));
    await assert.rejects(client.scoreRecommendations(wizardInput), (err) => err.status === status && err.rejected === true);
    await assert.rejects(client.compareProducts(['sm-001', 'sm-002']), (err) => err.status === status);
  });
}

for (const status of [404, 408, 429, 500, 502, 503]) {
  test(`P13 #58 api: respons ${status} (layanan tidak tersedia) memakai fallback berlabel`, async () => {
    const client = api(async () => failing(status));
    assert.equal((await client.scoreRecommendations(wizardInput)).source, 'fallback');
    assert.equal((await client.compareProducts(['sm-001', 'sm-002'])).source, 'fallback');
  });
}

// Wizard
async function submitWizard(scoreRecommendations) {
  const h = createHarness('app/wizard/page.js', { '@/lib/api': { scoreRecommendations } }, { window: { scrollTo() {} }, console: { error() {} } });
  h.states[0] = 4; // currentStep = langkah prioritas
  h.render();
  const button = find(h.tree, (e) => e.type === 'button' && text(e).includes('Hitung Skor Rekomendasi'))[0];
  await button.props.onClick();
  await h.settle();
  return h;
}
const statusBox = (tree) => find(tree, (e) => e.props.role === 'status')[0];

test('P13 #58 wizard: hasil fallback menampilkan banner role=status', async () => {
  const h = await submitWizard(async () => ({ results: [], source: 'fallback' }));
  const banner = statusBox(h.tree);
  assert.ok(banner, 'banner fallback harus tampil');
  assert.match(text(banner), /tidak tersedia atau menolak sementara.*dihitung lokal dari data katalog cadangan/);
});

test('P13 #58 wizard: hasil dari server tidak menampilkan banner', async () => {
  const h = await submitWizard(async () => ({ results: [], source: 'api' }));
  assert.equal(statusBox(h.tree), undefined);
  assert.equal(find(h.tree, (e) => e.props.results !== undefined).length, 1, 'hasil tetap tampil');
});

test('P13 #58 wizard: penolakan 422 tampil sebagai role=alert di langkah 4, tanpa alert() dan tanpa hasil', async () => {
  const error = Object.assign(new Error('x'), { status: 422, rejected: true });
  let alerts = 0;
  const h = createHarness('app/wizard/page.js', { '@/lib/api': { scoreRecommendations: async () => { throw error; } } },
    { window: { scrollTo() {} }, console: { error() {} }, alert: () => { alerts += 1; } });
  h.states[0] = 4;
  h.render();
  await find(h.tree, (e) => e.type === 'button' && text(e).includes('Hitung Skor Rekomendasi'))[0].props.onClick();
  await h.settle();
  const alert = find(h.tree, (e) => e.props.role === 'alert')[0];
  assert.match(text(alert), /ditolak server \(kode 422\)/);
  assert.equal(alerts, 0);
  assert.equal(h.states[0], 4, 'tetap di langkah 4');
  assert.equal(find(h.tree, (e) => e.props.results !== undefined).length, 0);
});

// Compare
function comparePage(compareProducts, list) {
  const compareList = list || [{ id: 'sm-001' }, { id: 'sm-002' }];
  return createHarness('app/compare/page.js', {
    '@/context/CompareContext': { useCompare: () => ({ compareList, clearCompare() {}, addToCompare() {} }) },
    '@/lib/api': { compareProducts },
    '@/components/compare/ComparisonMatrix': { __esModule: true, default: () => null },
  }, { console: { error() {} } });
}

test('P13 #58 compare: hasil fallback menampilkan banner role=status', async () => {
  const h = comparePage(async (ids) => ({ products: ids.map((id) => ({ id })), highlights: [], source: 'fallback' }));
  await h.settle();
  assert.match(text(statusBox(h.tree)), /tidak tersedia atau menolak sementara.*dihitung lokal dari data katalog cadangan/);
});

test('P13 #58 compare: hasil dari server tidak menampilkan banner', async () => {
  const h = comparePage(async (ids) => ({ products: ids.map((id) => ({ id })), highlights: [], source: 'api' }));
  await h.settle();
  assert.equal(statusBox(h.tree), undefined);
});

test('P13 #58 compare: penolakan 422 tampil sebagai role=alert, bukan matriks fallback', async () => {
  const h = comparePage(async () => { throw Object.assign(new Error('x'), { status: 422, rejected: true }); });
  await h.settle();
  assert.match(text(find(h.tree, (e) => e.props.role === 'alert')[0]), /ditolak server \(kode 422\)/);
  assert.equal(statusBox(h.tree), undefined);
});

test('P13 #58 compare: respons lama (#13) tidak memunculkan banner setelah daftar dikosongkan', async () => {
  let selection = [{ id: 'sm-001' }, { id: 'sm-002' }];
  let resolveRequest;
  const h = createHarness('app/compare/page.js', {
    '@/context/CompareContext': { useCompare: () => ({ compareList: selection, clearCompare() {}, addToCompare() {} }) },
    '@/lib/api': { compareProducts: () => new Promise((resolve) => { resolveRequest = resolve; }) },
    '@/components/compare/ComparisonMatrix': { __esModule: true, default: () => null },
  }, { console: { error() {} } });
  selection = [];
  h.render();
  resolveRequest({ products: [{ id: 'sm-001' }], highlights: [], source: 'fallback' });
  await h.settle();
  assert.equal(statusBox(h.tree), undefined);
});

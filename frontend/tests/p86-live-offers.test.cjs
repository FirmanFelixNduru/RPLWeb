// #86: sumber serpapi/brand_jsonld diakui live, marketplace dinormalkan, dan hemat dihitung dari penawaran live.
const assert = require('node:assert/strict');
const { test } = require('node:test');
const createHarness = require('./helpers/hook-harness.cjs');
const { find, text } = createHarness;

async function renderTab(prices) {
  const harness = createHarness(
    'components/product/TabValue.js',
    { '@/lib/api': { getLiveMarketplacePrices: async () => ({ prices, last_updated: 'baru saja' }) } },
    { console },
    { product: { id: 'sm-004', name: 'Xiaomi 14 Ultra', price: 15000000, score_value: 80 } },
  );
  await harness.settle();
  const tree = harness.tree;
  const links = find(tree, (node) => node.type === 'a');
  const priced = find(tree, (node) => typeof node.props.price === 'number').map((node) => node.props.price);
  return { body: text(tree), links, priced };
}

const offer = (marketplace, price, source) => ({
  marketplace, price, source, seller: marketplace, available: true, url: 'https://example.co.id/p',
});

test('#86 serpapi dan brand_jsonld tampil sebagai penawaran live, bukan fallback', async () => {
  const { body, priced } = await renderTab([
    offer('Shopee', 14500000, 'serpapi'),
    offer('Xiaomi Indonesia', 14900000, 'brand_jsonld'),
  ]);
  assert.match(body, /Penawaran live terverifikasi/);
  assert.match(body, /Live Marketplace/);
  assert.match(body, /Resmi Brand/);
  assert.match(body, /Harga Marketplace Terendah \(Terverifikasi\)/);
  assert.match(body, /Hemat Rp 500\.000/);
  assert.ok(priced.includes(14500000));
  assert.doesNotMatch(body, /Data Acuan Fallback|Mode Acuan Offline|Scraping dan fallback|Bukan pencocokan live/);
});

test('#86 marketplace ganda digabung dan baris fallback dibuang saat ada penawaran live', async () => {
  const { body, links } = await renderTab([
    offer('Shopee.Co.Id', 14800000, 'serpapi'),
    offer('Shopee', 14700000, 'serpapi'),
    offer('Tokopedia.Com', 15100000, 'serpapi'),
    offer('Tokopedia', 14000000, 'fallback'),
    offer('Lazada', 14100000, 'fallback'),
  ]);
  assert.equal(links.length, 2);
  assert.doesNotMatch(body, /Shopee\.Co\.Id|Tokopedia\.Com|Lazada|Data Acuan Fallback/);
  assert.match(body, /Hemat Rp 300\.000/);
});

test('#86 hanya fallback tetap berlabel acuan dan tidak dihitung hemat', async () => {
  const { body, links } = await renderTab([offer('Tokopedia', 14000000, 'fallback'), offer('Shopee', 14100000, 'fallback')]);
  assert.equal(links.length, 2);
  assert.match(body, /Data Acuan Fallback/);
  assert.match(body, /Mode Acuan Offline \(Fallback\)/);
  assert.doesNotMatch(body, /Hemat Rp/);
});

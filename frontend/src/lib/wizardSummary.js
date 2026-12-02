/**
 * Fungsi murni pembuat ringkasan teks hasil wizard (fitur "Salin hasil").
 * Tanpa akses DOM/clipboard agar mudah dites.
 */

export const formatRupiah = (value) => {
  const amount = Number(value);
  return `Rp ${(Number.isFinite(amount) ? Math.round(amount) : 0).toLocaleString('id-ID')}`;
};

const formatScore = (score) => {
  const num = typeof score === 'number' ? score : parseFloat(score);
  return Number.isFinite(num) ? Math.round(num * 10) / 10 : 0;
};

const CATEGORY_LABELS = { smartphone: 'Smartphone', laptop: 'Laptop', tablet: 'Tablet', tws: 'TWS / Audio', smartwatch: 'Smartwatch' };
const categoryLabel = (category) => CATEGORY_LABELS[category] || (category ? String(category) : '-');

// Urut menurut `rank` (jika ada); bila tidak, urutan data dipertahankan.
const byRank = (results) =>
  results
    .map((item, index) => ({ item, index }))
    .sort((a, b) => {
      const ra = Number.isFinite(a.item?.rank) ? a.item.rank : Infinity;
      const rb = Number.isFinite(b.item?.rank) ? b.item.rank : Infinity;
      return ra - rb || a.index - b.index;
    })
    .map(({ item }) => item);

export function buildResultsText({ category, budgetMin, budgetMax, scenarios = [], results = [] } = {}) {
  const ranked = byRank(Array.isArray(results) ? results.filter((r) => r && r.product) : []).slice(0, 3);
  const lines = [
    'CompareBuy - Hasil Rekomendasi Wizard',
    `Kategori: ${categoryLabel(category)}`,
    `Budget: ${formatRupiah(budgetMin)} - ${formatRupiah(budgetMax)}`,
    `Skenario: ${scenarios.length > 0 ? scenarios.join(', ') : '-'}`,
    '',
  ];

  if (ranked.length === 0) {
    lines.push('Belum ada rekomendasi yang cocok dengan kriteria ini.');
  } else {
    lines.push(`Peringkat teratas (${ranked.length}):`);
    ranked.forEach((item, index) => {
      lines.push(`${index + 1}. ${item.product.name} - ${formatRupiah(item.product.price)} - Skor ${formatScore(item.total_score)}/100`);
    });
  }
  return lines.join('\n');
}

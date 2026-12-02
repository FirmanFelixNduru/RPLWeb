import { CATEGORIES } from '@/data/products';

// Preset rentang anggaran (dipakai FilterPanel dan penyimpanan state di URL).
export const PRICE_RANGES = [
  { label: 'Semua Budget', min: 0, max: null },
  { label: '< Rp 5 Juta', min: 0, max: 5000000 },
  { label: 'Rp 5 - 15 Juta', min: 5000000, max: 15000000 },
  { label: 'Rp 15 - 25 Juta', min: 15000000, max: 25000000 },
  { label: '> Rp 25 Juta', min: 25000000, max: null },
];

export const SORT_OPTIONS = ['score', 'price_asc', 'price_desc', 'name'];
export const DEFAULT_CATALOG_STATE = {
  searchQuery: '',
  selectedCategory: '',
  selectedBrand: '',
  selectedPriceRange: PRICE_RANGES[0],
  sortBy: 'score',
};

const MAX_TEXT = 100;

function parsePriceRange(value) {
  const match = /^(\d+)-(\d*)$/.exec(value || '');
  if (!match) return PRICE_RANGES[0];
  const min = Number(match[1]);
  const max = match[2] === '' ? null : Number(match[2]);
  return PRICE_RANGES.find((range, index) => index > 0 && range.min === min && range.max === max) || PRICE_RANGES[0];
}

// URL query (string atau URLSearchParams) -> state katalog. Nilai tidak valid diabaikan (jadi default).
// Merek hanya dibersihkan spasinya di sini; keberadaannya di katalog divalidasi setelah produk dimuat.
export function parseCatalogParams(search) {
  const params = new URLSearchParams(search || '');
  const category = (params.get('kategori') || '').trim();
  const sort = (params.get('urut') || '').trim();
  return {
    searchQuery: (params.get('cari') || '').trim().slice(0, MAX_TEXT),
    selectedCategory: CATEGORIES.some((c) => c.id === category) ? category : '',
    selectedBrand: (params.get('merek') || '').trim().slice(0, MAX_TEXT),
    selectedPriceRange: parsePriceRange((params.get('harga') || '').trim()),
    sortBy: SORT_OPTIONS.includes(sort) ? sort : 'score',
  };
}

// State katalog -> query string tanpa '?'. Nilai default tidak ditulis.
export function serializeCatalogParams(state) {
  const params = new URLSearchParams();
  const range = state.selectedPriceRange || PRICE_RANGES[0];
  const query = (state.searchQuery || '').trim().slice(0, MAX_TEXT);
  if (state.selectedCategory) params.set('kategori', state.selectedCategory);
  if (state.selectedBrand) params.set('merek', state.selectedBrand);
  if (range.min > 0 || range.max != null) params.set('harga', `${range.min}-${range.max ?? ''}`);
  if (query) params.set('cari', query);
  if (state.sortBy && state.sortBy !== 'score') params.set('urut', state.sortBy);
  return params.toString();
}

// Nama merek kanonik (huruf besar/kecil sesuai katalog) bila ada produknya pada kategori itu; kosong bila tidak ada.
export function findBrand(products, category, brand) {
  const wanted = (brand || '').toLowerCase();
  const match = products.find((p) => (!category || p.category === category) && p.brand.toLowerCase() === wanted);
  return match ? match.brand : '';
}

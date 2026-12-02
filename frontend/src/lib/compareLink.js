/**
 * Fungsi murni untuk tautan perbandingan: /compare?ids=sm-001,sm-004
 * Tanpa DOM/clipboard agar mudah dites.
 */

export const MAX_SHARED_PRODUCTS = 4;

/**
 * Parse nilai parameter `ids`. ID dibaca berurutan (urutan kolom = urutan ID, fix #12).
 * Duplikat dan ID tidak dikenal diabaikan; lebih dari `max` ID valid dipotong.
 */
export function parseCompareIds(raw, knownIds, max = MAX_SHARED_PRODUCTS) {
  const known = new Set(knownIds);
  const result = { ids: [], unknown: [], duplicates: [], trimmed: [] };
  if (typeof raw !== 'string') return result;
  const seen = new Set();
  for (const part of raw.split(',')) {
    const id = part.trim();
    if (!id) continue;
    if (seen.has(id)) {
      result.duplicates.push(id);
    } else if (!known.has(id)) {
      seen.add(id);
      result.unknown.push(id);
    } else if (result.ids.length >= max) {
      seen.add(id);
      result.trimmed.push(id);
    } else {
      seen.add(id);
      result.ids.push(id);
    }
  }
  return result;
}

/** ['sm-001','sm-004'] -> 'sm-001,sm-004' (koma tidak di-encode, tiap ID di-encode). */
export function serializeCompareIds(ids) {
  return ids.map((id) => encodeURIComponent(id)).join(',');
}

export function buildCompareUrl(origin, ids) {
  return `${origin}/compare?ids=${serializeCompareIds(ids)}`;
}

const MAX_LISTED_IDS = 3;
const MAX_ID_LENGTH = 20;

// Teks dari URL tidak tepercaya: batasi jumlah dan panjang ID yang ditampilkan.
function formatIds(ids) {
  const unique = [...new Set(ids)];
  const shown = unique.slice(0, MAX_LISTED_IDS).map((id) => (id.length > MAX_ID_LENGTH ? `${id.slice(0, MAX_ID_LENGTH)}…` : id));
  const rest = unique.length - shown.length;
  return rest > 0 ? `${shown.join(', ')} dan ${rest} lainnya` : shown.join(', ');
}

/** Pesan Indonesia untuk hal yang diabaikan saat membaca tautan; string kosong bila semua valid. */
export function describeCompareLinkIssues({ unknown = [], duplicates = [], trimmed = [] }, max = MAX_SHARED_PRODUCTS) {
  const notes = [];
  if (unknown.length > 0) notes.push(`ID tidak dikenal diabaikan: ${formatIds(unknown)}.`);
  if (duplicates.length > 0) notes.push(`ID ganda diabaikan: ${formatIds(duplicates)}.`);
  if (trimmed.length > 0) notes.push(`Maksimal ${max} produk, ${formatIds(trimmed)} tidak dimuat.`);
  return notes.join(' ');
}

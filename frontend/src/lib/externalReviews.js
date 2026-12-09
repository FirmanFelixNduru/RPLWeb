/**
 * Ulasan eksternal (kurasi, link-first). Fungsi murni: validasi tautan, pelabelan, dan pemilihan ringkasan.
 * Daftar domain harus sama persis dengan `ALLOWED_DOMAINS` di backend (app/services/external_reviews.py).
 */

export const ALLOWED_DOMAINS = [
  'youtube.com', 'www.youtube.com', 'youtu.be',
  'reddit.com', 'www.reddit.com',
  'gsmarena.com', 'www.gsmarena.com',
  'x.com', 'www.x.com',
  'tokopedia.com', 'www.tokopedia.com',
  'shopee.co.id',
  'kaskus.co.id', 'www.kaskus.co.id',
  'jagatreview.com', 'www.jagatreview.com',
  'yangcanggih.com', 'www.yangcanggih.com',
];

export const PLATFORM_LABELS = {
  youtube: 'YouTube',
  reddit: 'Reddit',
  gsmarena: 'GSMArena',
  x: 'X',
  tokopedia: 'Tokopedia',
  shopee: 'Shopee',
  kaskus: 'Kaskus',
  jagatreview: 'Jagat Review',
  yangcanggih: 'YangCanggih',
};

export const SOURCE_TYPE_LABELS = {
  video_review: 'Ulasan video',
  editorial_review: 'Ulasan editorial',
  community_post: 'Diskusi komunitas',
  user_comment: 'Komentar pengguna',
};

export const SENTIMENT_LABELS = {
  positive: 'Cenderung positif',
  mixed: 'Beragam',
  negative: 'Cenderung negatif',
};

/** True hanya untuk https:// polos (tanpa userinfo/port) dengan hostname yang persis ada di daftar domain. */
export function isSafeReviewUrl(url) {
  if (typeof url !== 'string' || !url || url.length > 512 || /[\s\u0000-\u001f\u007f\\<>"'`]/.test(url)) return false;
  let parsed;
  try {
    parsed = new URL(url);
  } catch {
    return false;
  }
  return parsed.protocol === 'https:' && !parsed.username && !parsed.password && !parsed.port &&
    ALLOWED_DOMAINS.includes(parsed.hostname.toLowerCase());
}

const isText = (value) => typeof value === 'string' && value.trim().length > 0;

/** Hanya ulasan dengan field wajib lengkap, platform dikenal, dan tautan aman yang boleh dirender. */
export function sanitizeReviews(list) {
  if (!Array.isArray(list)) return [];
  return list.filter((r) => r && typeof r === 'object' &&
    isText(r.id) && isText(r.author) && isText(r.excerpt) &&
    Object.hasOwn(PLATFORM_LABELS, r.platform) && isSafeReviewUrl(r.source_url));
}

export function platformLabel(platform) {
  return Object.hasOwn(PLATFORM_LABELS, platform) ? PLATFORM_LABELS[platform] : 'Sumber lain';
}

export function sourceTypeLabel(type) {
  return Object.hasOwn(SOURCE_TYPE_LABELS, type) ? SOURCE_TYPE_LABELS[type] : 'Ulasan';
}

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];

/** '2024-02-09' -> '9 Feb 2024'. Nilai tidak valid mengembalikan string kosong. */
export function formatReviewDate(value) {
  const match = typeof value === 'string' ? /^(\d{4})-(\d{2})-(\d{2})$/.exec(value) : null;
  if (!match) return '';
  const month = Number(match[2]);
  const day = Number(match[3]);
  if (month < 1 || month > 12 || day < 1 || day > 31) return '';
  return `${day} ${MONTHS[month - 1]} ${match[1]}`;
}

/** Pilih sampai `max` tautan untuk ringkasan, utamakan platform berbeda lalu yang terbaru. */
export function pickSummaryLinks(reviews, max = 2) {
  const safe = sanitizeReviews(reviews);
  const picked = [];
  const seen = new Set();
  for (const review of safe) {
    if (!seen.has(review.platform)) { picked.push(review); seen.add(review.platform); }
  }
  for (const review of safe) {
    if (!picked.includes(review)) picked.push(review);
  }
  return picked.slice(0, max);
}

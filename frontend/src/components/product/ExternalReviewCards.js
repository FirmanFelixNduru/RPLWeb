'use client';

import React from 'react';
import { ExternalLink, BadgeCheck, Loader2, ShieldAlert } from 'lucide-react';
import { useExternalReviews } from '@/lib/useExternalReviews';
import { platformLabel, sourceTypeLabel, formatReviewDate, SENTIMENT_LABELS } from '@/lib/externalReviews';

const PLATFORM_BADGE = {
  youtube: 'bg-red-50 text-red-800 border-red-200 dark:bg-red-950/40 dark:text-red-300 dark:border-red-900/60',
  reddit: 'bg-orange-50 text-orange-800 border-orange-200 dark:bg-orange-950/40 dark:text-orange-300 dark:border-orange-900/60',
  gsmarena: 'bg-sky-50 text-sky-800 border-sky-200 dark:bg-sky-950/40 dark:text-sky-300 dark:border-sky-900/60',
};
const DEFAULT_BADGE = 'bg-slate-100 text-slate-800 border-slate-200 dark:bg-slate-800 dark:text-slate-200 dark:border-slate-700';

export function ReviewCard({ review }) {
  const label = platformLabel(review.platform);
  const published = formatReviewDate(review.published_at);
  const checked = formatReviewDate(review.captured_at);
  const sentiment = SENTIMENT_LABELS[review.sentiment];
  return (
    <li>
      <a
        href={review.source_url}
        target="_blank"
        rel="noopener noreferrer"
        aria-label={`${review.title || review.author} di ${label}, buka sumber asli di tab baru`}
        className="group block h-full p-4 rounded-2xl bg-white dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 hover:border-indigo-400 dark:hover:border-indigo-500 hover:shadow-md transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 dark:focus-visible:outline-indigo-400"
      >
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className={`px-2 py-0.5 rounded-full border font-bold ${PLATFORM_BADGE[review.platform] || DEFAULT_BADGE}`}>
            {label}
          </span>
          <span className="px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-200 font-semibold">
            {sourceTypeLabel(review.source_type)}
          </span>
          {sentiment && <span className="text-slate-600 dark:text-slate-400">{sentiment}</span>}
        </div>

        {review.title && (
          <h5 className="mt-2 text-sm font-bold text-slate-900 dark:text-white break-words">{review.title}</h5>
        )}
        <p className="mt-1 text-xs text-slate-600 dark:text-slate-400 break-words">
          {review.author}{published ? ` · ${published}` : ''}
        </p>
        <p className="mt-2 text-sm text-slate-700 dark:text-slate-200 leading-relaxed italic break-words">
          &ldquo;{review.excerpt}&rdquo;
        </p>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-x-3 gap-y-1 text-xs">
          <span className="inline-flex items-center gap-1.5 font-bold text-indigo-700 dark:text-indigo-300 group-hover:underline underline-offset-2">
            <ExternalLink className="w-3.5 h-3.5" aria-hidden="true" />
            Baca di {label}
          </span>
          {checked && (
            <span className="inline-flex items-center gap-1 text-slate-600 dark:text-slate-400">
              <BadgeCheck className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" aria-hidden="true" />
              Tautan dicek {checked}
            </span>
          )}
        </div>
      </a>
    </li>
  );
}

export default function ExternalReviewCards({ productId, productName }) {
  const { status, reviews } = useExternalReviews(productId, 10);

  return (
    <section aria-labelledby="external-reviews-title" className="space-y-3">
      <div>
        <h4 id="external-reviews-title" className="text-base font-bold text-slate-900 dark:text-white">
          Review Nyata &amp; Sumber Platform
        </h4>
        <p className="text-xs text-slate-600 dark:text-slate-400 mt-1">
          Kutipan singkat dari ulasan di platform lain{productName ? ` tentang ${productName}` : ''}. Klik kartu untuk
          membuka sumber aslinya di tab baru.
        </p>
      </div>

      {status === 'loading' && (
        <p role="status" className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-400">
          <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" /> Memuat ulasan dari platform...
        </p>
      )}
      {status === 'unavailable' && (
        <p role="status" className="flex items-start gap-2 text-xs font-medium text-amber-800 dark:text-amber-300">
          <ShieldAlert className="w-4 h-4 flex-shrink-0 mt-0.5" aria-hidden="true" />
          Ulasan dari platform belum bisa dimuat saat ini. Coba buka kembali tab ini nanti.
        </p>
      )}
      {status === 'ready' && reviews.length === 0 && (
        <p role="status" className="text-xs text-slate-600 dark:text-slate-400">
          Belum ada ulasan platform yang dikurasi untuk produk ini.
        </p>
      )}
      {status === 'ready' && reviews.length > 0 && (
        <ul className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {reviews.map((review) => <ReviewCard key={review.id} review={review} />)}
        </ul>
      )}
    </section>
  );
}

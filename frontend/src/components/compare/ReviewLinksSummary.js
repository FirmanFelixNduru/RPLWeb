'use client';

import React from 'react';
import { ExternalLink } from 'lucide-react';
import { useExternalReviews } from '@/lib/useExternalReviews';
import { pickSummaryLinks, platformLabel, sourceTypeLabel } from '@/lib/externalReviews';

export function ProductReviewLinks({ product }) {
  const { status, reviews } = useExternalReviews(product.id, 10);
  const links = pickSummaryLinks(reviews, 2);

  return (
    <li className="p-3 rounded-xl bg-white dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 min-w-0">
      <h4 className="text-sm font-bold text-slate-900 dark:text-white break-words">{product.name}</h4>
      {status === 'loading' && (
        <p role="status" className="mt-1 text-xs text-slate-600 dark:text-slate-400">Memuat tautan ulasan...</p>
      )}
      {status === 'unavailable' && (
        <p className="mt-1 text-xs text-amber-800 dark:text-amber-300">Tautan ulasan belum bisa dimuat.</p>
      )}
      {status === 'ready' && links.length === 0 && (
        <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">Belum ada ulasan terverifikasi.</p>
      )}
      {links.length > 0 && (
        <ul className="mt-2 space-y-1">
          {links.map((review) => (
            <li key={review.id}>
              <a
                href={review.source_url}
                target="_blank"
                rel="noopener noreferrer"
                aria-label={`${review.author} di ${platformLabel(review.platform)}, buka sumber asli di tab baru`}
                className="flex items-start gap-2 min-h-[44px] py-2 text-xs font-semibold text-indigo-700 dark:text-indigo-300 hover:underline underline-offset-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 dark:focus-visible:outline-indigo-400 rounded"
              >
                <ExternalLink className="w-3.5 h-3.5 mt-0.5 flex-shrink-0" aria-hidden="true" />
                <span className="break-words min-w-0">
                  {platformLabel(review.platform)} · {review.author}
                  <span className="block font-normal text-slate-600 dark:text-slate-400">{sourceTypeLabel(review.source_type)}</span>
                </span>
              </a>
            </li>
          ))}
        </ul>
      )}
    </li>
  );
}

export default function ReviewLinksSummary({ products }) {
  const list = Array.isArray(products) ? products.filter((p) => p?.id) : [];
  if (list.length < 2) return null;
  return (
    <section aria-labelledby="review-links-title" className="space-y-3">
      <div>
        <h3 id="review-links-title" className="text-base font-bold text-slate-900 dark:text-white">
          Ulasan terverifikasi per produk
        </h3>
        <p className="text-xs text-slate-600 dark:text-slate-400 mt-1">
          Tautan ke ulasan asli di platform lain. Dibuka di tab baru.
        </p>
      </div>
      <ul className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        {list.map((product) => <ProductReviewLinks key={product.id} product={product} />)}
      </ul>
    </section>
  );
}

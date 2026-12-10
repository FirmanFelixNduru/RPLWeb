import React from 'react';
import { Check } from 'lucide-react';

/** Ringkasan "Keunggulan Utama" tiap produk (dari `key_differences`). Tidak dirender bila kosong. */
export default function KeyDifferencesPanel({ items = [] }) {
  if (!items.some((item) => item.advantages.length > 0)) return null;

  return (
    <section aria-labelledby="key-differences-title" className="space-y-3">
      <h3 id="key-differences-title" className="text-base sm:text-lg font-bold text-slate-900 dark:text-white">
        Keunggulan Utama
      </h3>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {items.map((item) => (
          <div key={item.product_id} className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <h4 className="text-sm font-bold text-slate-900 dark:text-white">Mengapa pilih {item.product_name}?</h4>
            {item.advantages.length === 0 ? (
              <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">Tidak ada keunggulan menonjol pada data yang tersedia.</p>
            ) : (
              <ul className="mt-2 space-y-2">
                {item.advantages.map((point) => (
                  <li key={point.spec_key} className="flex items-start gap-2 text-xs text-slate-700 dark:text-slate-300">
                    <Check aria-hidden="true" className="w-3.5 h-3.5 mt-0.5 flex-shrink-0 text-emerald-600 dark:text-emerald-400" />
                    <span className="min-w-0 flex-1 leading-snug">{point.headline}</span>
                    {point.delta_badge && (
                      <span className="flex-shrink-0 text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 dark:bg-emerald-900/60 dark:text-emerald-200">
                        {point.delta_badge}
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}

import React from 'react';

/** Bar skor per sektor ala NanoReview (dari `sector_comparison`), untuk 2-4 produk. */
export default function SectorScoreBars({ rows = [], products = [] }) {
  const visible = rows.filter((row) => row.applicable);
  if (visible.length === 0) return null;

  const summary = products
    .map((p) => `${p.name} unggul ${visible.filter((r) => !r.is_tie && r.winner_ids.includes(p.id)).length} sektor`)
    .join(' · ');
  const hasWinners = visible.some((row) => row.winner_ids.length > 0);

  return (
    <section aria-labelledby="sector-scores-title" className="p-4 sm:p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
      <div>
        <h3 id="sector-scores-title" className="text-base sm:text-lg font-bold text-slate-900 dark:text-white">Skor Per Sektor</h3>
        {hasWinners && <p className="text-xs text-slate-500 dark:text-slate-400">{summary}</p>}
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-x-6 gap-y-4">
        {visible.map((row) => (
          <div key={row.dimension} className="space-y-1.5">
            <div className="flex items-center justify-between text-xs font-semibold text-slate-700 dark:text-slate-300">
              <span>{row.label}</span>
              {row.is_tie ? (
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">Setara</span>
              ) : row.delta > 0 ? (
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 dark:bg-emerald-900/60 dark:text-emerald-200">+{row.delta} poin</span>
              ) : null}
            </div>
            {products.map((p) => {
              const score = row.scores[p.id];
              const winner = !row.is_tie && row.winner_ids.includes(p.id);
              return (
                <div key={p.id} className="flex items-center gap-2 text-[11px]">
                  <span className="w-24 sm:w-32 flex-shrink-0 truncate text-slate-500 dark:text-slate-400" title={p.name}>{p.name}</span>
                  <div aria-hidden="true" className="flex-1 h-2 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                    <div
                      className={`h-full rounded-full ${winner ? 'bg-emerald-500' : 'bg-indigo-400 dark:bg-indigo-500'}`}
                      style={{ width: `${score ?? 0}%` }}
                    />
                  </div>
                  <span className={`w-7 flex-shrink-0 text-right font-bold ${winner ? 'text-emerald-700 dark:text-emerald-300' : 'text-slate-600 dark:text-slate-300'}`}>
                    {score ?? '—'}
                  </span>
                </div>
              );
            })}
          </div>
        ))}
      </div>
    </section>
  );
}

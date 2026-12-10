import React from 'react';

/** Baris tbody untuk `spec_sections`: dikelompokkan per seksi, "Setara" netral di kolom label. */
export default function AtomicSpecRows({ sections = [], products = [], differencesOnly = false, collapsed = {}, onToggleSection }) {
  return sections.map((section) => {
    const rows = differencesOnly ? section.rows.filter((row) => row.is_different) : section.rows;
    if (rows.length === 0) return null;
    const open = !collapsed[section.id];

    return (
      <React.Fragment key={section.id}>
        <tr id={`spec-${section.id}`} className="bg-slate-100 dark:bg-slate-800">
          <td colSpan={products.length + 1} className="px-4">
            <button
              type="button"
              onClick={() => onToggleSection(section.id)}
              aria-expanded={open}
              className="sticky left-4 min-h-[44px] inline-flex items-center gap-2 font-black uppercase tracking-wider text-[11px] text-indigo-700 dark:text-indigo-300"
            >
              <span aria-hidden="true">{open ? '▼' : '▶'}</span>
              <span>{section.title} ({section.diff_count} perbedaan)</span>
            </button>
          </td>
        </tr>
        {open && rows.map((row) => (
          <tr key={row.key} className="hover:bg-slate-50 dark:hover:bg-slate-800/40 transition-colors">
            <td className="sticky left-0 z-10 p-4 font-semibold text-slate-600 dark:text-slate-400 bg-slate-50 dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800">
              <span className="block">{row.label}</span>
              {!row.is_different && (
                <span className="inline-block mt-1 text-[10px] font-semibold px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700">
                  Setara
                </span>
              )}
            </td>
            {products.map((p) => {
              const cell = row.cells[p.id] || { display_value: '—' };
              return (
                <td
                  key={p.id}
                  className={`p-4 border-l border-slate-200 dark:border-slate-800 align-top ${
                    cell.is_winner
                      ? 'bg-emerald-50/70 dark:bg-emerald-950/25 text-emerald-950 dark:text-emerald-100 font-bold'
                      : 'text-slate-700 dark:text-slate-300'
                  }`}
                >
                  <span className="block leading-snug break-words">{cell.display_value}</span>
                  {cell.sub_label && (
                    <span className="block mt-0.5 text-[11px] font-normal text-slate-500 dark:text-slate-400 break-words">{cell.sub_label}</span>
                  )}
                  {cell.is_winner && (
                    <span className="inline-block mt-1 text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-700 text-white">
                      {cell.delta_text ? `Unggul · ${cell.delta_text}` : 'Unggul'}
                    </span>
                  )}
                </td>
              );
            })}
          </tr>
        ))}
      </React.Fragment>
    );
  });
}

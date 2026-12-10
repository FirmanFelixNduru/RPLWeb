'use client';

import React, { useState, useEffect, useRef } from 'react';
import { Scale, Plus, Trash2, Loader2, Info, Link2, Check } from 'lucide-react';
import { useCompare } from '@/context/CompareContext';
import { compareProducts } from '@/lib/api';
import ComparisonMatrix from '@/components/compare/ComparisonMatrix';
import ReviewLinksSummary from '@/components/compare/ReviewLinksSummary';
import { PRODUCTS } from '@/data/products';
import { parseCompareIds, buildCompareUrl, describeCompareLinkIssues } from '@/lib/compareLink';

export default function ComparePage() {
  const { compareList: dockList, clearCompare, addToCompare } = useCompare();
  const [comparisonData, setComparisonData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [loadError, setLoadError] = useState('');
  const [showAddDropdown, setShowAddDropdown] = useState(false);
  // Tautan /compare?ids=... ditampilkan tanpa menimpa dock milik pengunjung.
  const [shared, setShared] = useState(null); // { products, issues }
  const [linkError, setLinkError] = useState('');
  const [copyState, setCopyState] = useState('idle'); // idle | copied | failed
  const [shareUrl, setShareUrl] = useState('');
  // Mode (dock atau tautan) ditentukan sebelum fetch pertama agar tidak ada request sia-sia.
  // Di server/tanpa window tidak ada ?ids=, jadi langsung dianggap sudah dicek.
  const [linkChecked, setLinkChecked] = useState(() => typeof window === 'undefined');
  const compareList = shared ? shared.products : dockList;
  const addButtonRef = useRef(null);
  const shareInputRef = useRef(null);

  useEffect(() => {
    if (copyState === 'failed') shareInputRef.current?.select();
  }, [copyState]);

  // Esc closes the add-product dropdown and returns focus to its trigger.
  useEffect(() => {
    if (!showAddDropdown) return undefined;
    const onKeyDown = (event) => {
      if (event.key !== 'Escape') return;
      setShowAddDropdown(false);
      addButtonRef.current?.focus();
    };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, [showAddDropdown]);

  // Baca ?ids= sekali saat halaman dibuka (halaman diprerender statis, jadi dibaca di sisi klien).
  useEffect(() => {
    if (typeof window === 'undefined') return;
    const raw = new URLSearchParams(window.location.search).get('ids');
    const parsed = parseCompareIds(raw, PRODUCTS.map((p) => p.id));
    const issues = describeCompareLinkIssues(parsed);
    queueMicrotask(() => {
      setLinkChecked(true);
      if (raw === null) return;
      if (parsed.ids.length >= 2) {
        setShared({ products: parsed.ids.map((id) => PRODUCTS.find((p) => p.id === id)), issues });
      } else {
        setLinkError(`Tautan perbandingan tidak memuat minimal 2 produk yang valid, jadi dock Anda yang ditampilkan. ${issues}`.trim());
      }
    });
  }, []);

  const closeShared = () => {
    setShared(null);
    setLinkError('');
    window.history.replaceState(null, '', '/compare');
  };

  const handleCopyLink = async () => {
    const url = buildCompareUrl(window.location.origin, compareList.map((p) => p.id));
    setShareUrl(url);
    try {
      await navigator.clipboard.writeText(url);
      setCopyState('copied');
    } catch {
      setCopyState('failed');
    }
  };

  // Fetch comparison data whenever compareList changes
  useEffect(() => {
    let isActive = true;
    async function loadMatrix() {
      if (!linkChecked) return;
      setComparisonData(null);
      setLoadError('');
      setCopyState('idle');
      if (compareList.length < 2) {
        setLoading(false);
        return;
      }

      setLoading(true);
      try {
        const ids = compareList.map((p) => p.id);
        const data = await compareProducts(ids);
        if (isActive) setComparisonData(data);
      } catch (err) {
        console.error('Failed to load comparison data:', err);
        if (isActive) {
          setLoadError(
            err?.status
              ? `Permintaan perbandingan ditolak server (kode ${err.status}). Coba ubah pilihan produk.`
              : 'Gagal memuat perbandingan. Silakan coba lagi.'
          );
        }
      } finally {
        if (isActive) setLoading(false);
      }
    }
    loadMatrix();
    return () => { isActive = false; };
  }, [compareList, linkChecked]);

  // Products available to add (not already in compare)
  const availableToAdd = PRODUCTS.filter(
    (p) => !dockList.some((cp) => cp.id === p.id)
  );

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 sm:py-12 space-y-8">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-indigo-600 dark:text-indigo-400 text-xs font-bold uppercase tracking-wider">
            <Scale className="w-4 h-4" />
            <span>Matriks Komparasi Multi-Perangkat</span>
          </div>
          <h1 className="text-2xl sm:text-4xl font-black text-slate-900 dark:text-white mt-1">
            Perbandingan Side-by-Side
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 mt-1">
            Penanda otomatis (Auto-Highlighting) membantu melihat keunggulan riil di setiap sektor spesifikasi.
          </p>
          {!loading && comparisonData?.source === 'fallback' && (
            <div
              role="status"
              className="mt-3 inline-flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs font-medium bg-amber-50 dark:bg-amber-950/40 text-amber-800 dark:text-amber-300 border border-amber-200 dark:border-amber-800/60"
            >
              <Info className="w-3.5 h-3.5 text-amber-600 dark:text-amber-400 flex-shrink-0" />
              <span>
                Layanan perbandingan tidak tersedia atau menolak sementara. Matriks ini dihitung lokal dari data katalog cadangan. Periksa kembali harga dan detail produk sebelum mengambil keputusan.
              </span>
            </div>
          )}
          <p
            aria-live="polite"
            className={`text-xs font-semibold [&:not(:empty)]:mt-3 ${
              copyState === 'failed' ? 'text-amber-800 dark:text-amber-300' : 'text-emerald-700 dark:text-emerald-300'
            }`}
          >
            {copyState === 'copied' && 'Tautan disalin'}
            {copyState === 'failed' && 'Clipboard tidak tersedia. Salin tautan berikut secara manual.'}
          </p>
          {copyState === 'failed' && (
            <input
              ref={shareInputRef}
              readOnly
              value={shareUrl}
              aria-label="Tautan perbandingan, siap disalin"
              onFocus={(event) => event.target.select()}
              className="block w-full max-w-xl mt-2 p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs text-slate-800 dark:text-slate-200"
            />
          )}
          {!loading && loadError && (
            <p role="alert" className="mt-3 text-xs font-semibold text-rose-700 dark:text-rose-300">
              {loadError}
            </p>
          )}
        </div>

        {/* Actions */}
        <div className="flex flex-wrap items-center gap-2.5 self-start sm:self-center">
          {compareList.length >= 2 && (
            <button
              type="button"
              onClick={handleCopyLink}
              className="min-h-[44px] inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-indigo-200 dark:border-indigo-800 text-xs font-semibold text-indigo-700 dark:text-indigo-300 hover:bg-indigo-50 dark:hover:bg-indigo-950/40 transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 dark:focus-visible:outline-indigo-400"
            >
              {copyState === 'copied' ? <Check className="w-3.5 h-3.5" /> : <Link2 className="w-3.5 h-3.5" />}
              <span>Salin tautan</span>
            </button>
          )}

          {!shared && dockList.length > 0 && (
            <button
              type="button"
              onClick={clearCompare}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-800 text-xs font-semibold text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/30 transition-colors"
            >
              <Trash2 className="w-3.5 h-3.5" />
              <span>Kosongkan Matriks</span>
            </button>
          )}

          {!shared && dockList.length < 4 && (
            <div className="sm:relative">
              <button
                ref={addButtonRef}
                type="button"
                onClick={() => setShowAddDropdown(!showAddDropdown)}
                aria-expanded={showAddDropdown}
                aria-controls="add-product-dropdown"
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold shadow-md shadow-indigo-600/20 transition-all"
              >
                <Plus className="w-4 h-4" />
                <span>Tambah Produk ({dockList.length}/4)</span>
              </button>

              {/* Add Dropdown */}
              {showAddDropdown && (
                <div id="add-product-dropdown" className="absolute left-4 right-4 sm:left-auto sm:right-0 mt-2 sm:w-72 max-h-80 overflow-y-auto rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-2 z-50 animate-slide-up">
                  <span className="text-[11px] font-bold text-slate-400 px-3 py-1.5 block uppercase tracking-wider">
                    Pilih Produk untuk Ditambahkan:
                  </span>
                  {availableToAdd.map((p) => (
                    <button
                      key={p.id}
                      type="button"
                      onClick={() => {
                        addToCompare(p);
                        setShowAddDropdown(false);
                      }}
                      className="w-full p-2 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 text-left flex items-center gap-2.5 transition-colors"
                    >
                      <div className="w-8 h-8 rounded-lg bg-slate-100 dark:bg-slate-800 overflow-hidden flex-shrink-0">
                        <img
                          src={p.image}
                          alt={p.name}
                          className="w-full h-full object-cover"
                        />
                      </div>
                      <div className="truncate">
                        <div className="text-xs font-bold text-slate-800 dark:text-slate-200 truncate">
                          {p.name}
                        </div>
                        <div className="text-[10px] text-slate-400">
                          Rp {p.price.toLocaleString('id-ID')}
                        </div>
                      </div>
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {shared && (
        <div
          role="status"
          className="flex flex-col sm:flex-row sm:items-center gap-x-3 gap-y-1 px-3 py-2 rounded-xl text-xs font-medium bg-indigo-50 dark:bg-indigo-950/40 text-indigo-800 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800/60"
        >
          <span className="flex items-start gap-2">
            <Info className="w-3.5 h-3.5 mt-0.5 flex-shrink-0" />
            <span>Menampilkan {shared.products.length} produk dari tautan. {shared.issues}</span>
          </span>
          <button
            type="button"
            onClick={closeShared}
            className="min-h-[44px] self-start sm:self-center px-3 rounded-lg font-bold underline underline-offset-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 dark:focus-visible:outline-indigo-400"
          >
            Kembali ke dock saya
          </button>
        </div>
      )}
      {linkError && (
        <p role="alert" className="text-xs font-semibold text-rose-700 dark:text-rose-300">
          {linkError}
        </p>
      )}

      {/* Main Content Matrix */}
      {loading ? (
        <div className="text-center py-20 space-y-4">
          <Loader2 className="w-10 h-10 text-indigo-600 animate-spin mx-auto" />
          <h3 className="text-base font-bold text-slate-900 dark:text-white">
            Menganalisis Spesifikasi & Menentukan Auto-Highlighting...
          </h3>
        </div>
      ) : (
        <ComparisonMatrix
          readOnly={Boolean(shared)}
          products={comparisonData?.products || compareList}
          highlights={comparisonData?.highlights || []}
          isSameCategory={comparisonData?.is_same_category}
          winSummary={comparisonData?.win_summary}
          tiedSectorsSummary={comparisonData?.tied_sectors_summary}
          specSections={comparisonData?.spec_sections}
          keyDifferences={comparisonData?.key_differences}
          sectorComparison={comparisonData?.sector_comparison}
        />
      )}

      {!loading && !loadError && compareList.length >= 2 && (
        <ReviewLinksSummary products={comparisonData?.products || compareList} />
      )}
    </div>
  );
}

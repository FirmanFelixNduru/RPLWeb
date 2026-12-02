'use client';

import React, { useState, useRef, useEffect } from 'react';
import { Sparkles, Trophy, RotateCcw, Scale, Check, Eye, HelpCircle, Copy } from 'lucide-react';
import ScoreBadge from '@/components/ui/ScoreBadge';
import PriceTag from '@/components/ui/PriceTag';
import { useCompare } from '@/context/CompareContext';
import { SCENARIO_MAPPING } from '@/components/wizard/StepScenario';
import { buildResultsText } from '@/lib/wizardSummary';

// Helper to format bold markdown syntax (**text**) into strong tags
const formatMarkdownText = (text) => {
  if (!text) return null;
  const parts = text.split(/(\*\*.*?\*\*)/g);
  return parts.map((part, index) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return (
        <strong key={index} className="font-bold text-white dark:text-indigo-200">
          {part.slice(2, -2)}
        </strong>
      );
    }
    return part;
  });
};

export default function WizardResults({ results = [], onReset, wizardInput }) {
  const { addToCompare, isInCompare, openProductModal } = useCompare();
  const [copyState, setCopyState] = useState('idle'); // idle | copied | failed
  const fallbackRef = useRef(null);

  useEffect(() => {
    if (copyState === 'failed') fallbackRef.current?.select();
  }, [copyState]);

  if (!results || results.length === 0) {
    return (
      <div className="text-center py-12 space-y-4 max-w-md mx-auto">
        <div className="w-16 h-16 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-400 flex items-center justify-center mx-auto">
          <HelpCircle className="w-8 h-8" />
        </div>
        <h3 className="text-lg font-bold text-slate-900 dark:text-white">
          Tidak Ada Perangkat yang Ditemukan
        </h3>
        <p className="text-xs text-slate-500">
          Coba perlebar rentang anggaran Anda atau sesuaikan preferensi trade-off.
        </p>
        <button
          type="button"
          onClick={onReset}
          className="px-4 py-2 rounded-xl bg-indigo-600 text-white text-xs font-bold"
        >
          Ulangi Wizard
        </button>
      </div>
    );
  }

  const topPick = results[0];
  const dimensionLabels = {
    performance: 'Performa',
    camera: 'Kamera',
    battery: 'Baterai',
    display: 'Layar',
    build_quality: 'Build Quality',
    value: 'Value for Money',
    audio: 'Audio',
    software: 'Software',
  };
  const budgetFitLabels = {
    within: 'Sesuai budget',
    below: 'Di bawah budget',
    above: 'Di atas budget',
  };

  const scenarioTitles = (wizardInput?.scenarios || []).map((id) => {
    const known = (SCENARIO_MAPPING[wizardInput?.category] || []).find((sc) => sc.id === id || sc.scenarioKey === id);
    return known ? known.title : id;
  });
  const summaryText = buildResultsText({
    category: wizardInput?.category,
    budgetMin: wizardInput?.budget_min,
    budgetMax: wizardInput?.budget_max,
    scenarios: scenarioTitles,
    results,
  });

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(summaryText);
      setCopyState('copied');
    } catch {
      setCopyState('failed');
    }
  };

  return (
    <div className="space-y-8 max-w-4xl mx-auto">
      {/* Header Summary */}
      <div className="text-center space-y-2">
        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-indigo-50 dark:bg-indigo-950/80 text-indigo-700 dark:text-indigo-300 text-xs font-bold border border-indigo-200 dark:border-indigo-800">
          <Sparkles className="w-3.5 h-3.5 text-indigo-500" />
          <span>Hasil Kalkulasi Dynamic Scoring Engine</span>
        </div>
        <h2 className="text-2xl sm:text-3xl font-black text-slate-900 dark:text-white">
          Rekomendasi Gadget Paling Cocok untuk Anda
        </h2>
        <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 max-w-xl mx-auto">
          Dievaluasi dari {results.length} perangkat di kategori{' '}
          <strong className="capitalize text-indigo-600 dark:text-indigo-400">
            {wizardInput?.category}
          </strong>{' '}
          berdasarkan bobot matematis skenario & prioritas Anda.
        </p>

        <div className="pt-2 flex flex-wrap items-center justify-center gap-x-4 gap-y-1">
          <button
            type="button"
            onClick={onReset}
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-indigo-600 transition-colors"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Ubah Preferensi & Hitung Ulang</span>
          </button>
          <button
            type="button"
            onClick={handleCopy}
            className="min-h-[44px] inline-flex items-center gap-1.5 px-4 rounded-xl border border-indigo-200 dark:border-indigo-800 text-xs font-bold text-indigo-700 dark:text-indigo-300 hover:bg-indigo-50 dark:hover:bg-indigo-950/60 transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 dark:focus-visible:outline-indigo-400"
          >
            {copyState === 'copied' ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
            <span>Salin hasil</span>
          </button>
        </div>
        <p
          role="status"
          aria-live="polite"
          className={`text-xs font-semibold min-h-[1rem] ${
            copyState === 'failed' ? 'text-amber-800 dark:text-amber-300' : 'text-emerald-700 dark:text-emerald-300'
          }`}
        >
          {copyState === 'copied' && 'Hasil disalin ke clipboard.'}
          {copyState === 'failed' && 'Clipboard tidak tersedia. Pilih dan salin teks di bawah secara manual.'}
        </p>
        {copyState === 'failed' && (
          <textarea
            ref={fallbackRef}
            readOnly
            rows={10}
            value={summaryText}
            aria-label="Ringkasan hasil rekomendasi, siap disalin"
            onFocus={(event) => event.target.select()}
            className="block w-full max-w-xl mx-auto mt-2 p-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-left text-xs text-slate-800 dark:text-slate-200 font-mono"
          />
        )}
      </div>

      {/* #1 Top Pick Hero Card */}
      {topPick && (
        <div className="relative p-6 sm:p-8 rounded-3xl bg-gradient-to-br from-indigo-900 via-indigo-950 to-slate-950 text-white shadow-2xl shadow-indigo-950/40 border border-indigo-700/50 overflow-hidden">
          {/* Decorative badge */}
          <div className="absolute top-4 right-4 z-10 flex items-center gap-1.5 px-3 py-1 rounded-full bg-amber-400 text-slate-950 text-xs font-black uppercase tracking-wider shadow-lg">
            <Trophy className="w-3.5 h-3.5" />
            <span>Pilihan Nomor 1</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-12 gap-6 items-center">
            {/* Image with real photo, object-contain, and error fallback */}
            <div className="md:col-span-4 aspect-square rounded-2xl bg-white/10 dark:bg-white/5 p-3 overflow-hidden backdrop-blur-md border border-white/10 flex items-center justify-center">
              <img
                src={topPick.product.image || topPick.product.image_url || '/default-placeholder.svg'}
                alt={topPick.product.name}
                className="w-full h-full object-contain rounded-xl"
                onError={(e) => {
                  e.target.onerror = null;
                  e.target.src = '/default-placeholder.svg';
                }}
              />
            </div>

            {/* Content */}
            <div className="md:col-span-8 space-y-4">
              <div>
                <span className="text-xs font-bold uppercase tracking-wider text-indigo-300">
                  {topPick.product.brand} • {topPick.product.category}
                </span>
                <h3 className="text-xl sm:text-3xl font-black text-white mt-0.5">
                  {topPick.product.name}
                </h3>
                <div className="flex flex-wrap items-center gap-3 mt-2">
                  <PriceTag price={topPick.product.price} size="lg" className="text-white" />
                  <ScoreBadge score={topPick.total_score} size="md" showLabel={true} />
                  <span className="text-xs font-semibold text-indigo-200">
                    {budgetFitLabels[topPick.budget_fit] || 'Status budget tidak tersedia'}
                  </span>
                </div>
              </div>

              {topPick.score_breakdown?.length > 0 && (
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                  {topPick.score_breakdown.map((item) => (
                    <div
                      key={item.dimension}
                      className="rounded-lg border border-white/10 bg-white/5 px-3 py-2"
                    >
                      <div className="text-[10px] font-semibold text-indigo-200">
                        {dimensionLabels[item.dimension] || item.dimension}
                      </div>
                      <div className="text-sm font-bold text-white">
                        {item.raw_score}/100
                      </div>
                      <div className="text-[10px] text-indigo-200/80">
                        Bobot {(item.weight * 100).toFixed(1)}%
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {/* Contextual Narrative: Why this product with markdown bold formatting */}
              <div className="p-4 rounded-xl bg-white/10 backdrop-blur-md border border-white/15 text-xs sm:text-sm text-indigo-100 leading-relaxed whitespace-pre-line">
                {formatMarkdownText(topPick.why_this_product)}
              </div>

              {/* Actions */}
              <div className="flex flex-wrap items-center gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => addToCompare(topPick.product)}
                  className={`px-4 py-2.5 rounded-xl text-xs font-bold transition-all flex items-center gap-2 ${
                    isInCompare(topPick.product.id)
                      ? 'bg-emerald-500 text-white'
                      : 'bg-white/20 hover:bg-white/30 text-white'
                  }`}
                >
                  {isInCompare(topPick.product.id) ? (
                    <Check className="w-4 h-4" />
                  ) : (
                    <Scale className="w-4 h-4" />
                  )}
                  <span>{isInCompare(topPick.product.id) ? 'Tersimpan di Dock' : 'Tambah ke Komparasi'}</span>
                </button>

                <button
                  type="button"
                  onClick={(event) => openProductModal(topPick.product, event.currentTarget)}
                  className="px-5 py-2.5 rounded-xl text-xs font-bold bg-white text-indigo-950 hover:bg-indigo-50 shadow-lg transition-all flex items-center gap-2"
                >
                  <Eye className="w-4 h-4" />
                  <span>Lihat Rincian & Harga Live</span>
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Ranked List for Remaining Results */}
      <div className="space-y-4">
        <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <span>Alternatif Peringkat Selanjutnya</span>
          <span className="text-xs text-slate-500 font-normal">
            (Peringkat 2 hingga {results.length})
          </span>
        </h3>

        <div className="space-y-3">
          {results.slice(1).map((item) => {
            const inComp = isInCompare(item.product.id);

            return (
              <div
                key={item.product.id}
                className="p-4 sm:p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-indigo-400 dark:hover:border-indigo-600 transition-all shadow-sm flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4"
              >
                <div className="flex items-center gap-4">
                  {/* Rank badge */}
                  <div className="w-9 h-9 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-200 font-black text-sm flex items-center justify-center flex-shrink-0">
                    #{item.rank}
                  </div>

                  {/* Real photo thumbnail with object-contain & error fallback */}
                  <div className="w-16 h-16 sm:w-20 sm:h-20 rounded-xl bg-slate-100 dark:bg-slate-800 p-1.5 flex items-center justify-center flex-shrink-0 overflow-hidden border border-slate-200 dark:border-slate-700">
                    <img
                      src={item.product.image || item.product.image_url || '/default-placeholder.svg'}
                      alt={item.product.name}
                      className="w-full h-full object-contain"
                      onError={(e) => {
                        e.target.onerror = null;
                        e.target.src = '/default-placeholder.svg';
                      }}
                    />
                  </div>

                  <div>
                    <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
                      {item.product.brand}
                    </span>
                    <h4
                      className="text-sm sm:text-base font-bold text-slate-900 dark:text-white hover:text-indigo-600 cursor-pointer"
                    >
                      <button
                        type="button"
                        onClick={(event) => openProductModal(item.product, event.currentTarget)}
                        className="text-left focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 dark:focus-visible:outline-indigo-400"
                      >
                        {item.product.name}
                      </button>
                    </h4>
                    <div className="flex items-center gap-2 mt-1">
                      <PriceTag price={item.product.price} size="sm" />
                      <span className="text-[11px] text-slate-500">
                        • {item.budget_fit === 'within' ? 'Sesuai Budget' : item.budget_fit === 'below' ? 'Hemat Budget' : 'Di atas Budget'}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="flex items-center justify-between sm:justify-end gap-3 w-full sm:w-auto pt-2 sm:pt-0 border-t sm:border-t-0 border-slate-100 dark:border-slate-800">
                  <ScoreBadge score={item.total_score} size="md" />

                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => addToCompare(item.product)}
                      className={`p-2 rounded-xl text-xs font-bold transition-all ${
                        inComp
                          ? 'bg-emerald-600 text-white'
                          : 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-indigo-50'
                      }`}
                      title={inComp ? 'Tersimpan di Dock' : 'Tambah ke Komparasi'}
                    >
                      {inComp ? <Check className="w-4 h-4" /> : <Scale className="w-4 h-4" />}
                    </button>

                    <button
                      type="button"
                      onClick={(event) => openProductModal(item.product, event.currentTarget)}
                      className="px-3 py-2 rounded-xl text-xs font-bold bg-indigo-600 hover:bg-indigo-500 text-white transition-colors"
                    >
                      Rincian
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

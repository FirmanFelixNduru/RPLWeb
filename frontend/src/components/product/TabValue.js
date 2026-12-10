'use client';

import React, { useEffect, useState, useRef, useCallback } from 'react';
import { ShoppingBag, ExternalLink, RefreshCw, Sparkles, Info } from 'lucide-react';
import { getLiveMarketplacePrices } from '@/lib/api';
import PriceTag from '@/components/ui/PriceTag';

const PRICE_STATUS_MAP = {
  // 1. MSRP Peluncuran Resmi (3 SKU dengan bukti siaran pers peluncuran resmi Indonesia)
  'sm-001': 'MSRP Peluncuran Resmi (Samsung Indonesia)',
  'sm-005': 'MSRP Peluncuran Resmi (Xiaomi/POCO Indonesia)',
  'sm-006': 'MSRP Peluncuran Resmi (Samsung Indonesia)',

  // 2. Harga Ritel Resmi Terkini (5 SKU dengan bukti listing toko ritel resmi/distributor)
  'sm-002': 'Harga Ritel Resmi Terkini (iBox / Digimap ID)',
  'lp-001': 'Harga Ritel Resmi Terkini (iBox / Digimap ID)',
  'tw-001': 'Harga Ritel Resmi Terkini (iBox / Digimap ID)',
  'tw-002': 'Harga Ritel Resmi Terkini (Sony Indonesia)',
  'sw-001': 'Harga Ritel Resmi Terkini (iBox / Digimap ID)',

  // 3. Harga Resmi Historis (Samsung Newsroom ID - Rilis 17 Juli 2024)
  'tw-003': 'Harga Resmi Historis (Samsung Newsroom ID - Rilis 2024)',

  // 4. Harga Ritel Observasi Toko Resmi (5 SKU)
  'lp-002': 'Harga Ritel Observasi (Toko Resmi ID)',
  'lp-005': 'Harga Ritel Observasi (Toko Resmi ID)',
  'tb-002': 'Harga Ritel Observasi (Toko Resmi ID)',
  'sw-002': 'Harga Ritel Observasi (Toko Resmi ID)',
  'sw-003': 'Harga Ritel Observasi (Toko Resmi ID)',

  // 5. Pasar Impor / Non-ATPM Resmi (2 SKU)
  'sm-003': 'Harga Acuan Pasar Impor (Non-ATPM Resmi)',
  'sm-004': 'Harga Acuan Pasar Impor (Non-ATPM Resmi)',

  // 6. Harga Acuan Katalog Belum Terverifikasi (4 SKU)
  'tb-001': 'Harga Acuan Katalog (Belum Terverifikasi)',
  'lp-003': 'Harga Acuan Katalog (Belum Terverifikasi)',
  'lp-004': 'Harga Acuan Katalog (Belum Terverifikasi)',
  'tw-004': 'Harga Acuan Katalog (Belum Terverifikasi)',
};

// Sumber yang dianggap penawaran live; hanya "fallback" yang merupakan data acuan.
const SOURCE_BADGES = {
  brand_jsonld: 'Resmi Brand',
  serpapi: 'Live Marketplace',
  scraped: 'Terverifikasi Live',
  live: 'Terverifikasi Live',
};
const isLiveOffer = (offer) => Boolean(SOURCE_BADGES[offer?.source]);

// Pertahanan di sisi klien (backend sudah menormalkan): satu baris per marketplace.
const MARKETPLACE_ALIASES = {
  shopee: 'Shopee', shopeeindonesia: 'Shopee', shopeemall: 'Shopee',
  tokopedia: 'Tokopedia', tokopediaindonesia: 'Tokopedia',
  lazada: 'Lazada', lazadaindonesia: 'Lazada', lazmall: 'Lazada',
  blibli: 'Blibli', bukalapak: 'Bukalapak', eraspace: 'Eraspace', erafone: 'Eraspace',
  ibox: 'iBox', digimap: 'Digimap', bhinneka: 'Bhinneka',
  samsung: 'Samsung Indonesia', samsungindonesia: 'Samsung Indonesia',
  mi: 'Xiaomi Indonesia', xiaomiindonesia: 'Xiaomi Indonesia',
};

function canonicalMarketplace(name) {
  const base = String(name || '').split(' - ')[0].trim()
    .replace(/^(https?:\/\/)?(www\.)?/i, '')
    .replace(/(\.co\.id|\.com\.id|\.com|\.id|\.net)$/i, '');
  return MARKETPLACE_ALIASES[base.toLowerCase().replace(/[^a-z0-9]/g, '')] || base || String(name || '');
}

// Penawaran provider (SerpAPI / brand) tidak pernah dicampur dengan fallback; duplikat diambil yang termurah.
function normalizeOffers(offers) {
  const providerOnly = offers.some((offer) => ['serpapi', 'brand_jsonld', 'live'].includes(offer.source));
  const best = new Map();
  for (const offer of offers) {
    if (providerOnly && !isLiveOffer(offer)) continue;
    const marketplace = canonicalMarketplace(offer.marketplace);
    const key = marketplace.toLowerCase();
    const current = best.get(key);
    const better = !current
      || (isLiveOffer(offer) && !isLiveOffer(current))
      || (isLiveOffer(offer) === isLiveOffer(current) && offer.price < current.price);
    // Nama penjual yang hanya ejaan lain dari marketplace ikut dinormalkan.
    const seller = canonicalMarketplace(offer.seller).toLowerCase() === key ? marketplace : offer.seller;
    if (better) best.set(key, { ...offer, marketplace, seller });
  }
  return [...best.values()].sort((a, b) => a.price - b.price);
}

export default function TabValue({ product }) {
  const productId = product?.id;
  const [pricingData, setPricingData] = useState(null);
  const [loading, setLoading] = useState(Boolean(productId));
  const [refreshing, setRefreshing] = useState(false);
  const [prevProductId, setPrevProductId] = useState(productId);

  const activeTokenRef = useRef(null);
  const isMountedRef = useRef(true);

  if (prevProductId !== productId) {
    setPrevProductId(productId);
    setLoading(Boolean(productId));
    setRefreshing(false);
    setPricingData(null);
  }

  const applyResponse = useCallback((token, data, error) => {
    if (!isMountedRef.current || activeTokenRef.current !== token) {
      return;
    }
    if (error) {
      console.error('Failed to load prices:', error);
    } else {
      setPricingData(data);
    }
    setLoading(false);
    setRefreshing(false);
  }, []);

  const requestPrices = useCallback(async (targetId, token) => {
    try {
      const data = await getLiveMarketplacePrices(targetId);
      applyResponse(token, data, null);
    } catch (e) {
      applyResponse(token, null, e);
    }
  }, [applyResponse]);

  useEffect(() => {
    isMountedRef.current = true;
    if (!productId) return;

    const token = {};
    activeTokenRef.current = token;

    async function loadInitial() {
      await requestPrices(productId, token);
    }
    loadInitial();

    return () => {
      activeTokenRef.current = null;
    };
  }, [productId, requestPrices]);

  useEffect(() => {
    return () => {
      isMountedRef.current = false;
      activeTokenRef.current = null;
    };
  }, []);

  const handleRefresh = () => {
    if (!productId) return;
    setRefreshing(true);
    const refreshToken = {};
    activeTokenRef.current = refreshToken;
    requestPrices(productId, refreshToken);
  };

  if (!product) return null;

  const priceLabel = PRICE_STATUS_MAP[product.id] || 'Harga Acuan Katalog (Belum Terverifikasi)';

  // MSRP vs Best Marketplace Deal
  const prices = normalizeOffers(pricingData?.prices || []);

  // Pisahkan penawaran live (scraped, SerpAPI, situs brand) dari data acuan simulasi/fallback
  const verifiedOffers = prices.filter(isLiveOffer);
  const hasVerifiedOffers = verifiedOffers.length > 0;
  
  const verifiedLowestPrice = hasVerifiedOffers
    ? Math.min(...verifiedOffers.map((p) => p.price))
    : null;
    
  // Potensi hemat HANYA dihitung jika ada penawaran live terverifikasi
  const potentialSavings = hasVerifiedOffers && verifiedLowestPrice < product.price
    ? product.price - verifiedLowestPrice
    : 0;

  const sourceLabel = prices.length === 0
    ? 'Belum ada penawaran'
    : prices.every((offer) => offer.source === 'scraped')
      ? 'Hasil scraping live'
      : prices.every(isLiveOffer)
        ? 'Penawaran live terverifikasi'
        : prices.every((offer) => offer.source === 'fallback')
          ? 'Data acuan fallback (Belum diverifikasi live)'
          : 'Scraping dan fallback';

  return (
    <div className="space-y-6">
      {/* Marketplace price source and update time */}
      <div className="flex flex-col sm:flex-row items-center justify-between p-3.5 rounded-xl bg-slate-100 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 gap-2">
        <div className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300">
          <span className="relative flex h-2.5 w-2.5">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
            <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500" />
          </span>
          <span>
            Sumber harga: <strong>{sourceLabel}</strong>. Terakhir diperbarui{' '}
            <strong>{pricingData?.last_updated || 'Belum tersedia'}</strong>
          </span>
        </div>

        <button
          type="button"
          onClick={handleRefresh}
          disabled={refreshing}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold text-indigo-600 dark:text-indigo-400 hover:bg-indigo-50 dark:hover:bg-indigo-950/50 transition-colors disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? 'animate-spin' : ''}`} />
          <span>{refreshing ? 'Memperbarui Harga...' : 'Perbarui Harga'}</span>
        </button>
      </div>

      {/* MSRP vs Best Deal Highlight */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 flex flex-col justify-between">
          <div>
            <span className="text-xs font-semibold text-slate-500 dark:text-slate-400 block mb-1">
              {priceLabel}
            </span>
            <PriceTag price={product.price} size="lg" className="text-slate-600 dark:text-slate-400" />
          </div>
          {product.specs?.base_configuration && (
            <div className="mt-3 pt-2.5 border-t border-slate-200 dark:border-slate-700">
              <span className="text-[11px] font-semibold text-slate-500 dark:text-slate-400 block mb-1">
                Konfigurasi Dasar yang Diwakili Harga:
              </span>
              <span className="inline-block text-xs font-medium px-2.5 py-1 rounded-md bg-white dark:bg-slate-700 border border-slate-200 dark:border-slate-600 text-indigo-700 dark:text-indigo-300">
                {product.specs.base_configuration}
              </span>
            </div>
          )}
        </div>

        {hasVerifiedOffers ? (
          <div className="p-4 rounded-xl bg-gradient-to-br from-emerald-50 to-teal-50 dark:from-emerald-950/30 dark:to-teal-950/20 border border-emerald-300 dark:border-emerald-800/80">
            <div className="flex items-center justify-between mb-1">
              <span className="text-xs font-bold text-emerald-800 dark:text-emerald-300">
                Harga Marketplace Terendah (Terverifikasi)
              </span>
              {potentialSavings > 0 && (
                <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-500 text-white">
                  Hemat Rp {potentialSavings.toLocaleString('id-ID')}
                </span>
              )}
            </div>
            <PriceTag price={verifiedLowestPrice} size="lg" className="text-emerald-700 dark:text-emerald-300" />
          </div>
        ) : (
          <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-1">
                <span className="text-xs font-semibold text-slate-500 dark:text-slate-400">
                  Penawaran Live Terverifikasi
                </span>
                <span className="text-[10px] font-medium px-2 py-0.5 rounded-full bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-300">
                  Belum Tersedia
                </span>
              </div>
              <div className="text-sm font-semibold text-slate-600 dark:text-slate-300 mt-2">
                Mode Acuan Offline (Fallback)
              </div>
            </div>
            <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-2">
              Penawaran marketplace live belum terverifikasi secara real-time. Tidak dihitung ke potensi hemat.
            </p>
          </div>
        )}
      </div>

      {/* Catatan Varian Spesifikasi & Alternatif */}
      {product.specs?.variants_note && (
        <div className="p-3.5 rounded-xl bg-blue-50/70 dark:bg-blue-950/20 border border-blue-200 dark:border-blue-900/40 text-xs text-blue-900 dark:text-blue-200 flex items-start gap-2.5">
          <Info className="w-4 h-4 text-blue-600 dark:text-blue-400 shrink-0 mt-0.5" />
          <div className="space-y-0.5">
            <span className="font-bold block text-blue-950 dark:text-blue-300">
              Informasi Konfigurasi & Varian Alternatif:
            </span>
            <p className="text-slate-700 dark:text-slate-300 leading-relaxed">
              {product.specs.variants_note}
            </p>
          </div>
        </div>
      )}

      {/* Live Marketplace Comparison Cards */}
      <div className="space-y-3">
        <h4 className="text-xs font-bold uppercase tracking-wider text-slate-900 dark:text-white flex items-center gap-1.5">
          <ShoppingBag className="w-4 h-4 text-indigo-500" />
          <span>Penawaran dari Marketplace</span>
        </h4>

        {loading ? (
          <div className="space-y-2">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="h-16 rounded-xl bg-slate-200 dark:bg-slate-800 animate-pulse"
              />
            ))}
          </div>
        ) : (
          <div className="space-y-2.5">
            {prices.map((item, idx) => {
              const isLive = isLiveOffer(item);
              const isLowest = isLive && item.price === verifiedLowestPrice;

              // Marketplace brand colors
              let badgeColor = 'bg-emerald-500 text-white';
              if (item.marketplace.toLowerCase().includes('shopee')) {
                badgeColor = 'bg-orange-500 text-white';
              } else if (item.marketplace.toLowerCase().includes('lazada')) {
                badgeColor = 'bg-blue-600 text-white';
              }

              return (
                <div
                  key={idx}
                  className={`flex flex-col sm:flex-row sm:items-center justify-between p-3.5 sm:p-4 rounded-xl border transition-all ${
                    isLowest
                      ? 'bg-emerald-50/50 dark:bg-emerald-950/20 border-emerald-400 dark:border-emerald-700 ring-1 ring-emerald-400/30'
                      : 'bg-white dark:bg-slate-800/80 border-slate-200 dark:border-slate-700 hover:border-slate-300'
                  }`}
                >
                  <div className="flex items-center gap-3 mb-2 sm:mb-0">
                    <span
                      className={`text-xs font-bold px-2.5 py-1 rounded-lg shadow-sm ${badgeColor}`}
                    >
                      {item.marketplace}
                    </span>
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                          {item.seller}
                        </span>
                        <span className={`text-[10px] font-semibold px-2 py-0.5 rounded-md ${
                          isLive
                            ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/60 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-700'
                            : 'bg-amber-100 text-amber-800 dark:bg-amber-900/50 dark:text-amber-300 border border-amber-300 dark:border-amber-700'
                        }`}>
                          {SOURCE_BADGES[item.source] || 'Data Acuan Fallback'}
                        </span>
                        {isLowest && (
                          <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-900/60 text-emerald-800 dark:text-emerald-200 border border-emerald-300 dark:border-emerald-700">
                            Harga Termurah
                          </span>
                        )}
                      </div>

                      <div className="flex flex-col gap-1 mt-0.5">
                        <span className="text-[11px] text-slate-500 dark:text-slate-400">
                          {isLive
                            ? (item.available ? 'Harga terdeteksi; periksa stok di toko' : 'Tidak tersedia')
                            : 'Estimasi acuan statis (Belum diverifikasi live ke toko)'}
                        </span>
                        {item.target_configuration && (
                          <div className="flex flex-wrap items-center gap-1 text-[10px] text-slate-600 dark:text-slate-400">
                            <span className="px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-700/80 text-slate-700 dark:text-slate-300 border border-slate-200 dark:border-slate-600 font-medium">
                              {item.target_configuration}
                            </span>
                            {!isLive && (
                              <span className="italic text-slate-500 dark:text-slate-400">
                                (Bukan pencocokan live ke listing toko)
                              </span>
                            )}
                          </div>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center justify-between sm:justify-end gap-4">
                    <PriceTag price={item.price} size="md" className={isLowest ? 'text-emerald-600 dark:text-emerald-400' : ''} />
                    <a
                      href={item.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className={`inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl text-xs font-bold transition-all shadow-sm ${
                        isLowest
                          ? 'bg-emerald-600 hover:bg-emerald-500 text-white shadow-emerald-600/20'
                          : 'bg-slate-900 hover:bg-slate-800 dark:bg-slate-700 dark:hover:bg-slate-600 text-white'
                      }`}
                    >
                      <span>Kunjungi Toko</span>
                      <ExternalLink className="w-3.5 h-3.5" />
                    </a>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Value Breakdown Insights */}
      <div className="p-4 rounded-xl bg-indigo-50/50 dark:bg-indigo-950/20 border border-indigo-100 dark:border-indigo-900/40 text-xs space-y-2 text-indigo-950 dark:text-indigo-200">
        <h5 className="font-bold flex items-center gap-1.5 text-indigo-900 dark:text-indigo-300">
          <Sparkles className="w-4 h-4 text-indigo-500" />
          <span>Analisis Value Retention CompareBuy:</span>
        </h5>
        <p className="text-slate-700 dark:text-slate-300 leading-relaxed">
          Skor Value for Money produk ini berada di angka <strong>{product.score_value}/100</strong>. Perangkat ini diprediksi memiliki tingkat depresiasi harga stabil sekitar 15-20% per tahun pertama berkat popularitas merek dan ketersediaan suku cadang yang melimpah.
        </p>
      </div>
    </div>
  );
}

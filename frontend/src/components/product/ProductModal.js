'use client';

import React, { useState } from 'react';
import { X, Scale, Trash2, Sliders, MessageSquare, Shield, ShoppingBag } from 'lucide-react';
import { useCompare } from '@/context/CompareContext';
import { useModalDialog } from '@/lib/useModalDialog';
import PriceTag from '@/components/ui/PriceTag';
import TabSpecs from './TabSpecs';
import TabReviews from './TabReviews';
import TabWarranty from './TabWarranty';
import TabValue from './TabValue';

const PLACEHOLDER_IMAGE = '/default-placeholder.svg';

export function handleImageError(event) {
  const image = event.currentTarget;
  if (image.getAttribute('src') === PLACEHOLDER_IMAGE) return;
  image.src = PLACEHOLDER_IMAGE;
}

export default function ProductModal() {
  const { activeProductModal, closeProductModal, addToCompare, isInCompare, isCompareFull, compareFullMessage } = useCompare();
  const [activeTab, setActiveTab] = useState('specs');
  const [shownProductId, setShownProductId] = useState(null);
  const currentProductId = activeProductModal?.id ?? null;
  // Modal tetap ter-mount saat tertutup, jadi tab harus direset saat produk berganti atau modal ditutup.
  if (currentProductId !== shownProductId) {
    setShownProductId(currentProductId);
    setActiveTab('specs');
  }
  const { dialogRef, titleRef } = useModalDialog(Boolean(activeProductModal), closeProductModal);

  if (!activeProductModal) return null;

  const product = activeProductModal;
  const inCompare = isInCompare(product.id);
  // Dock penuh: tombol tambah dinonaktifkan dan alasannya dibacakan lewat region aria-live.
  const dockFull = Boolean(isCompareFull) && !inCompare;

  const tabs = [
    { id: 'specs', label: 'Spesifikasi', icon: Sliders },
    { id: 'reviews', label: 'User Experience & Review', icon: MessageSquare },
    { id: 'warranty', label: 'Garansi & Purna Jual', icon: Shield },
    { id: 'value', label: 'Marketplace Live & Value', icon: ShoppingBag },
  ];

  return (
    <dialog
      ref={dialogRef}
      role="dialog"
      aria-modal="true"
      aria-labelledby="product-dialog-title"
      className="fixed inset-0 z-50 m-0 h-full w-full max-h-none max-w-none border-0 text-inherit overflow-y-auto bg-slate-950/70 backdrop:bg-transparent backdrop-blur-sm open:flex items-center justify-center p-3 sm:p-6 animate-fade-in"
    >
      <div
        className="relative w-full max-w-4xl bg-white dark:bg-slate-900 rounded-3xl shadow-2xl border border-slate-200 dark:border-slate-800 overflow-hidden flex flex-col max-h-[90vh]"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Modal Header */}
        <div className="p-4 sm:p-6 border-b border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-900/90 flex items-start justify-between gap-4">
          <div className="flex items-center gap-4">
            <div className="w-16 h-16 sm:w-20 sm:h-20 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 p-1 flex-shrink-0 overflow-hidden">
              <img
                src={product.image || PLACEHOLDER_IMAGE}
                alt={product.name}
                onError={handleImageError}
                className="w-full h-full object-cover rounded-xl"
              />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-xs font-bold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">
                  {product.brand}
                </span>
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-slate-200 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-semibold uppercase">
                  {product.category}
                </span>
              </div>
              <h3 id="product-dialog-title" ref={titleRef} tabIndex={-1} className="text-lg sm:text-2xl font-extrabold text-slate-900 dark:text-white leading-tight">
                {product.name}
              </h3>
              <div className="flex items-center gap-2 mt-1">
                <PriceTag price={product.price} size="md" />
                <span className="text-xs text-slate-500 dark:text-slate-400">
                  Harga katalog
                </span>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => addToCompare(product)}
              disabled={dockFull}
              aria-describedby={dockFull ? 'product-dock-status' : undefined}
              className={`hidden sm:inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-bold transition-all disabled:opacity-60 disabled:cursor-not-allowed ${
                inCompare
                  ? 'bg-rose-700 hover:bg-rose-800 text-white'
                  : 'bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400 hover:bg-indigo-100'
              }`}
            >
              {inCompare ? <Trash2 className="w-3.5 h-3.5" /> : <Scale className="w-3.5 h-3.5" />}
              <span>{inCompare ? 'Hapus dari Dock' : 'Tambah ke Komparasi'}</span>
            </button>

            <button
              type="button"
              onClick={closeProductModal}
              aria-label="Tutup Modal"
              className="min-w-[44px] min-h-[44px] p-2 rounded-full text-slate-400 hover:text-slate-700 dark:hover:text-white hover:bg-slate-200 dark:hover:bg-slate-800 transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 dark:focus-visible:outline-indigo-400"
            >
              <X className="w-6 h-6" />
            </button>
          </div>
        </div>

        <p
          id="product-dock-status"
          role="status"
          aria-live="polite"
          className={dockFull ? 'px-4 sm:px-6 py-2 text-xs font-semibold text-amber-900 dark:text-amber-200 bg-amber-50 dark:bg-amber-950/40 border-b border-amber-200 dark:border-amber-900/60' : 'sr-only'}
        >
          {dockFull ? compareFullMessage : ''}
        </p>

        {/* Tab Navigation */}
        <div className="flex shrink-0 border-b border-slate-200 dark:border-slate-800 px-4 sm:px-6 overflow-x-auto bg-white dark:bg-slate-900">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.id;

            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-2 py-3 px-3.5 sm:px-4 text-xs sm:text-sm font-bold border-b-2 whitespace-nowrap transition-all ${
                  isActive
                    ? 'border-indigo-600 text-indigo-600 dark:text-indigo-400 dark:border-indigo-400'
                    : 'border-transparent text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                <Icon className="w-4 h-4" />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>

        {/* Modal Scrollable Body */}
        <div tabIndex={0} role="region" aria-label="Konten detail produk" className="p-4 sm:p-6 overflow-y-auto flex-1">
          {activeTab === 'specs' && <TabSpecs product={product} />}
          {activeTab === 'reviews' && <TabReviews product={product} />}
          {activeTab === 'warranty' && <TabWarranty product={product} />}
          {activeTab === 'value' && <TabValue product={product} />}
        </div>

        {/* Modal Footer (Mobile compare toggle) */}
        <div className="sm:hidden p-3 border-t border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900 flex justify-between items-center">
          <button
            type="button"
            onClick={() => addToCompare(product)}
            disabled={dockFull}
            aria-describedby={dockFull ? 'product-dock-status' : undefined}
            className={`w-full py-2.5 rounded-xl text-xs font-bold transition-all flex items-center justify-center gap-2 disabled:opacity-60 disabled:cursor-not-allowed ${
              inCompare
                ? 'bg-rose-700 hover:bg-rose-800 text-white'
                : 'bg-indigo-600 hover:bg-indigo-500 text-white'
            }`}
          >
            {inCompare ? <Trash2 className="w-4 h-4" /> : <Scale className="w-4 h-4" />}
            <span>{inCompare ? 'Hapus dari Dock' : 'Tambah ke Komparasi'}</span>
          </button>
        </div>
      </div>
    </dialog>
  );
}

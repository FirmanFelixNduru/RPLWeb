'use client';

import React, { createContext, useContext, useState, useEffect } from 'react';

const MAX_COMPARE = 4;
const STORAGE_KEY = 'comparebuy_dock';
export const COMPARE_FULL_MESSAGE = `Dock penuh: maksimal ${MAX_COMPARE} produk. Hapus salah satu produk untuk menambah yang lain.`;

export function sanitizeCompareList(items) {
  if (!Array.isArray(items)) return [];
  const seen = new Set();
  return items.filter((item) => {
    if (!item || typeof item.id !== 'string' || !item.id.trim() ||
        typeof item.name !== 'string' || !item.name.trim() ||
        !Number.isFinite(item.price) || item.price < 0 || seen.has(item.id)) return false;
    seen.add(item.id);
    return true;
  }).slice(0, MAX_COMPARE);
}

// Baca ulang dock dari storage (tab lain bisa mengubahnya). Bila storage kosong
// atau tidak terbaca, pakai `fallback`.
function readStoredList(fallback) {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    return saved ? sanitizeCompareList(JSON.parse(saved)) : fallback;
  } catch {
    return fallback;
  }
}

const CompareContext = createContext({
  compareList: [],
  isCompareFull: false,
  compareFullMessage: COMPARE_FULL_MESSAGE,
  addToCompare: () => {},
  removeFromCompare: () => {},
  isInCompare: () => false,
  clearCompare: () => {},
  activeProductModal: null,
  openProductModal: () => {},
  closeProductModal: () => {},
});

export function CompareProvider({ children }) {
  const [compareList, setCompareList] = useState([]);
  const [activeProductModal, setActiveProductModal] = useState(null);

  // Load saved comparison from session/local storage
  useEffect(() => {
    let isActive = true;
    queueMicrotask(() => {
      if (!isActive) return;
      try {
        const saved = localStorage.getItem('comparebuy_dock');
        if (saved) {
          const items = sanitizeCompareList(JSON.parse(saved));
          setCompareList(items);
          localStorage.setItem('comparebuy_dock', JSON.stringify(items));
        }
      } catch (e) {
        console.warn('Failed to parse saved compare dock items:', e);
      }
    });

    return () => {
      isActive = false;
    };
  }, []);

  // Sinkronkan dock saat tab lain mengubah localStorage.
  useEffect(() => {
    if (typeof window === 'undefined') return undefined;
    const onStorage = (event) => {
      if (event.key !== null && event.key !== STORAGE_KEY) return;
      setCompareList(readStoredList([]));
    };
    window.addEventListener('storage', onStorage);
    return () => window.removeEventListener('storage', onStorage);
  }, []);

  const saveToStorage = (items) => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
    } catch (e) {
      console.warn('Failed to save compare dock items:', e);
    }
  };

  const commit = (items) => {
    setCompareList(items);
    saveToStorage(items);
  };

  // Selalu mulai dari isi storage terbaru agar perubahan tab lain tidak tertimpa.
  const addToCompare = (product) => {
    const current = readStoredList(compareList);
    if (current.some((p) => p.id === product.id)) {
      // Already in list, remove it (toggle behavior)
      commit(current.filter((p) => p.id !== product.id));
      return false;
    }

    if (current.length >= MAX_COMPARE) {
      // Dock penuh: tombol di-disable dan pesan inline tampil di UI (tanpa alert()).
      setCompareList(current);
      return false;
    }

    commit([...current, product]);
    return true;
  };

  const removeFromCompare = (productId) => {
    commit(readStoredList(compareList).filter((p) => p.id !== productId));
  };

  const isInCompare = (productId) => {
    return compareList.some((p) => p.id === productId);
  };

  const clearCompare = () => {
    setCompareList([]);
    saveToStorage([]);
  };

  const openProductModal = (product, trigger) => {
    // Pointer activation does not focus buttons in every browser. Establish the
    // actual opener before the dialog effect captures the return-focus target.
    trigger?.focus({ preventScroll: true });
    setActiveProductModal(product);
  };

  const closeProductModal = () => {
    setActiveProductModal(null);
  };

  return (
    <CompareContext.Provider
      value={{
        compareList,
        isCompareFull: compareList.length >= MAX_COMPARE,
        compareFullMessage: COMPARE_FULL_MESSAGE,
        addToCompare,
        removeFromCompare,
        isInCompare,
        clearCompare,
        activeProductModal,
        openProductModal,
        closeProductModal,
      }}
    >
      {children}
    </CompareContext.Provider>
  );
}

export function useCompare() {
  const context = useContext(CompareContext);
  if (!context) {
    throw new Error('useCompare must be used within a CompareProvider');
  }
  return context;
}

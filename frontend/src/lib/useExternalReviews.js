'use client';

import { useEffect, useState } from 'react';
import { getExternalReviews } from '@/lib/api';

/** Muat ulasan eksternal satu produk. status: loading | ready | unavailable. */
export function useExternalReviews(productId, limit = 10) {
  const [state, setState] = useState({ key: null, status: 'loading', reviews: [] });
  const key = `${productId}|${limit}`;

  useEffect(() => {
    let active = true;
    if (!productId) return undefined;
    getExternalReviews(productId, { limit }).then((result) => {
      if (!active) return;
      setState({ key, status: result.unavailable ? 'unavailable' : 'ready', reviews: result.reviews });
    });
    return () => { active = false; };
  }, [productId, limit, key]);

  // Hasil milik produk lain dianggap belum ada (mencegah kilatan data lama saat produk berganti).
  return state.key === key ? { status: state.status, reviews: state.reviews } : { status: 'loading', reviews: [] };
}

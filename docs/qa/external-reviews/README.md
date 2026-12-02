# Audit UI: Review Nyata & Sumber Platform (#74)

Dijalankan 2 Desember 2026 pada build lokal (`next dev`) dengan API lokal
(`APP_ENV=development`, `ALLOW_CATALOG_FALLBACK=true`, data dari file seed).
Viewport 360 px disimulasikan dengan iframe selebar 360 px (viewport browser tertanam
tidak bisa diatur); lebar efektif 358 px.

| Pemeriksaan | Hasil |
| --- | --- |
| Overflow horizontal, kartu di modal Detail Produk (358 px) | Tidak ada (`scrollWidth` 358 = `innerWidth` 358) |
| Overflow horizontal, halaman Perbandingan (358 px) | Tidak ada (350 <= 358) |
| Tautan sumber di modal | 4 tautan, semua `target="_blank"`, `rel="noopener noreferrer"`, `https://` |
| Ringkasan Perbandingan | 2 tautan per produk (GSMArena + YouTube), area sentuh min 44 px |
| Light dan dark | Kedua mode diperiksa (screenshot di bawah) |
| Teks panjang (judul, kutipan terpanjang 277 karakter) | Membungkus, tidak memotong |

Keterbatasan: fokus keyboard hanya diberi lewat skrip, sehingga outline tidak terlihat
di screenshot; kelas `focus-visible:outline` ada di kode. Kontras tidak diukur dengan alat.

Screenshot: `detail-360-dark.png`, `detail-360-light.png`, `compare-360-dark.png`,
`compare-360-light.png`.

# Tugas P13 — CompareBuy v1.3.0

> Laporan pelaksanaan P13 (Project review: Finding Bug, Fixing Bug, Add small
> features) pada 2 Desember 2026 WIB. Rilis: [v1.3.0](https://github.com/FirmanFelixNduru/RPLWeb/releases/tag/v1.3.0)
> dari PR [#71](https://github.com/FirmanFelixNduru/RPLWeb/pull/71) (merge `b4bb0da`).
> Panduan lokal terbaru ada pada [HowToRun](../HowToRun.md).

## 1. Ringkasan

P13 meminta tiga hal: menemukan bug, memperbaiki bug, dan menambah fitur kecil
pada CompareBuy v1.2.1. Audit menemukan **15 bug** yang dapat direproduksi.
**10 bug diperbaiki** lewat issue #49–#58 dan PR #62–#68; **5 bug ditunda** dengan
alasan tertulis pada bagian 3. Tiga fitur kecil selesai: filter katalog di URL
(#59), tautan bagi perbandingan (#60), dan salin hasil wizard (#61). Semua
perubahan masuk `develop` lewat PR, CI hijau, lalu dirilis sebagai v1.3.0 setelah
PR #71 ke `main`. Frontend gate naik dari 208 menjadi 288 test; backend di CI naik
dari 471 menjadi 496 test, keduanya tanpa failed dan skipped.

## 2. Metode

### Pencarian bug

- **Uji langsung produksi v1.2.1** lewat browser tertanam dan `curl` ke API
  produksi dengan jeda antar-request, tanpa beban paralel.
- **Menjalankan kode scoring dan compare secara lokal** dengan input tepi
  (karakter NUL, wildcard `%` dan `_`, spasi tepi, nama tidak valid, ID duplikat).
- **Membaca kode** untuk alur yang sulit diuji dari luar, misalnya state dock
  dan respons fallback.
- **Skrip konsistensi data** untuk membandingkan `frontend/src/data/products.js`
  dengan data API.

### Verifikasi perbaikan

Setiap bug memakai alur: issue → branch `fix|feat/<issue>-<slug>` dari `develop`
→ PR ke `develop` (`Refs #n`) → CI hijau → review oleh agen reviewer → merge →
hapus branch. Regresi ditulis sebelum atau bersama perbaikan. Tes baru dijalankan
juga terhadap kode lama untuk memastikan tes itu memang gagal (lihat bagian 4).
Perbaikan diperiksa di Preview atau build lokal; hasil di produksi dicatat di bagian 6.

### Batasan alat

- **Viewport 360 px tidak selalu bisa diatur** di browser tertanam. Nama berkas
  screenshot menunjukkan viewport yang dipakai (360, 390, atau 1280 px).
- **Clipboard di browser tertanam menggantung** (`navigator.clipboard.writeText`
  tanpa izin). Hasil salin diverifikasi dengan `writeText` yang di-stub lewat
  `eval` di tab sendiri, lalu nilai yang ditulis dibaca kembali.
- **Tes PostgreSQL berjalan di CI, bukan di mesin penulis.** Secara lokal tiga
  modul PostgreSQL di-skip karena tidak ada `TEST_DATABASE_URL`.

## 3. Finding Bug

Daftar 15 bug yang dikonfirmasi dari audit. Status "diperbaiki" mencantumkan issue
dan PR; status "ditunda" mencantumkan alasan.

| ID | Severity | Area | Deskripsi singkat | Status |
| --- | --- | --- | --- | --- |
| BUG-01 | High | Backend, frontend | Anggaran hanya penalti lunak: ponsel Rp22 juta berada di peringkat #2 untuk anggaran Rp4,5 juta. Preset wizard ada yang tidak memuat produk dalam anggaran (ponsel "Budget Pelajar", TWS "Mid-Range", tablet "Pro Flagship"). Narasi memakai format en-US `Rp 3,000,000`. | Ditunda: perubahan perhitungan skor butuh keputusan desain. Berkas: `backend/app/services/scoring.py`, `frontend/src/components/wizard/StepBudget.js` |
| BUG-02 | High | Backend, frontend, data | Dimensi yang tidak berlaku (kamera dan layar bernilai 0 untuk TWS dan smartwatch) tetap membawa bobot. Skor terbaik TWS hanya 66,9. Skor katalog memakai rata-rata yang ikut memasukkan nol. | Ditunda: perlu keputusan desain bobot dimensi |
| BUG-03 | Medium | Backend | "Unggul" palsu untuk GPU, refresh rate, storage, dan RAM | Diperbaiki: #49 (PR #64) |
| BUG-04 | Medium | Backend | Highlight salah untuk satuan baterai (hari vs jam), ketahanan air (IP vs ATM), dan codec, ANC, driver TWS | Ditunda: perlu parser per field |
| BUG-05 | Medium | Frontend | Budget wizard tidak direset saat kategori diganti | Diperbaiki: #50 (PR #63) |
| BUG-06 | Medium | Frontend | Dock kehilangan produk saat dua tab terbuka (lost update) | Diperbaiki: #51 (PR #65) |
| BUG-07 | Medium | Backend | Karakter NUL pada pencarian menghasilkan 503 "Database service unavailable" | Diperbaiki: #52 (PR #62) |
| BUG-08 | Low | Backend | Wildcard `%` dan `_` tidak di-escape; spasi tepi tidak dipotong | Diperbaiki: #53 (PR #62) |
| BUG-09 | Low | Backend | `sort_by=name` case-sensitive; parameter `sort` yang salah nama diabaikan diam-diam | Diperbaiki: #54 (PR #62). Nama parameter `sort` yang salah dibiarkan karena frontend hanya memakai `sort_by` |
| BUG-10 | Low | Frontend | Tab modal produk tidak direset saat produk lain dibuka | Diperbaiki: #55 (PR #65) |
| BUG-11 | Low | Frontend | Tombol "Tersimpan di Dock" justru menghapus produk; batas 4 memakai `alert()` | Diperbaiki: #56 (PR #65) |
| BUG-12 | Low | Frontend | Filter merek tidak dipersempit oleh kategori | Diperbaiki: #57 (PR #67) |
| BUG-13 | Medium | Data | `products.js` di frontend dan data API berbeda untuk 20 dari 20 produk (spesifikasi dan tag) | Ditunda: utang teknis; perlu satu sumber kebenaran |
| BUG-14 | Medium | Frontend | Saat API gagal, wizard dan compare memakai hitungan lokal tanpa pemberitahuan. Respons 4xx asli juga ikut tertelan. | Diperbaiki: #58 (PR #68) |
| BUG-15 | Low | Frontend | Halaman 404 bawaan Next.js (bahasa Inggris) tanpa tautan ke beranda | Ditunda: tindak lanjut kecil |

**Ringkasan status:** 10 diperbaiki (BUG-03, 05, 06, 07, 08, 09, 10, 11, 12, 14)
dan 5 ditunda (BUG-01, 02, 04, 13, 15).

### Sudah benar (diuji, tidak ada bug)

- Validasi API konsisten mengembalikan 422 untuk query dan body yang tidak valid.
- Compare menolak daftar kosong, 1 produk, lebih dari 4, dan ID duplikat.
- Modal: Esc dan pengembalian fokus berfungsi.
- Dock: persistensi dan batas 4 produk berfungsi.
- Penyimpanan tema, CTA beranda, format rupiah.
- Tidak ada ID duplikat atau skor di luar rentang pada data API.

### Dugaan tidak terbukti

Tujuh dugaan awal diuji dan dinyatakan tidak terbukti, sehingga tidak masuk daftar
bug di atas:

1. Pencarian tag dengan koma ("gaming, flagship") mengembalikan 0 hasil. Itu sesuai
   desain DB (AND antar-tag), bukan bug terpisah.
2. Beban bundel data `PRODUCTS` statis. Tidak diukur.
3. Query ganda `join(brand)` untuk `search` bersama `brand`. Berjalan benar di
   produksi (5 hasil).
4. Overflow slider 360 px dan kontras warna. Sudah tercatat sebagai UI-03 dan UI-07
   pada audit UI.
5. Perbandingan satu produk. Pesan "Pilih Minimal 1 Perangkat Pembanding" tampil
   dengan benar.
6. Spasi di pencarian UI katalog. Sisi klien sudah memotong spasi; hanya pemanggilan
   API langsung yang terpengaruh (masuk BUG-08).
7. Dugaan modal tidak menangkap Tab. Kode menanganinya; Tab tidak diuji secara
   interaktif.

## 4. Fixing Bug

Jumlah test dihitung dari PR body. Angka "gagal pada kode lama" berarti tes baru
dijalankan terhadap kode sebelum perbaikan.

| Issue | PR | Perubahan | Test regresi | Bukti |
| --- | --- | --- | --- | --- |
| [#49](https://github.com/FirmanFelixNduru/RPLWeb/issues/49) | [#64](https://github.com/FirmanFelixNduru/RPLWeb/pull/64) | Highlight "Unggul" hanya dari konfigurasi dasar; TB dikonversi ke GB | 7 test `TestFalseHighlightRegression` di `backend/tests/test_compare.py`; 6 gagal pada kode lama (RAM tidak berubah) | [49-before.txt](evidence/49-before.txt), [49-after.txt](evidence/49-after.txt) |
| [#50](https://github.com/FirmanFelixNduru/RPLWeb/issues/50) | [#63](https://github.com/FirmanFelixNduru/RPLWeb/pull/63) | Budget wizard mengikuti preset tengah kategori saat kategori berganti | 7 test di `p13-wizard-compare-50.test.cjs`; 6 gagal pada kode lama | [50-before-tws-budget-390.png](evidence/50-before-tws-budget-390.png), [50-after-tws-budget-390.png](evidence/50-after-tws-budget-390.png) |
| [#51](https://github.com/FirmanFelixNduru/RPLWeb/issues/51), [#55](https://github.com/FirmanFelixNduru/RPLWeb/issues/55), [#56](https://github.com/FirmanFelixNduru/RPLWeb/issues/56) | [#65](https://github.com/FirmanFelixNduru/RPLWeb/pull/65) | Sinkronisasi dock lintas tab; reset tab modal; tombol "Tersimpan di Dock" tidak menghapus; batas 4 memakai pesan inline | 12 test di `p13-catalog-dock.test.cjs`; pada kode lama #51 gagal 4, #55 gagal 2, #56 gagal 6 | [55-before-tab-stuck.png](evidence/55-before-tab-stuck.png), [55-after-tab-reset.png](evidence/55-after-tab-reset.png), [56-before-modal-in-dock.png](evidence/56-before-modal-in-dock.png), [56-after-modal-in-dock.png](evidence/56-after-modal-in-dock.png), [56-before-modal-dock-full.png](evidence/56-before-modal-dock-full.png), [56-after-modal-dock-full.png](evidence/56-after-modal-dock-full.png), [56-after-catalog-dock-full.png](evidence/56-after-catalog-dock-full.png) |
| [#52](https://github.com/FirmanFelixNduru/RPLWeb/issues/52), [#53](https://github.com/FirmanFelixNduru/RPLWeb/issues/53), [#54](https://github.com/FirmanFelixNduru/RPLWeb/issues/54) | [#62](https://github.com/FirmanFelixNduru/RPLWeb/pull/62) | NUL dibersihkan dari `search`, `brand`, `tags`, dan `product_id`; `DataError` menjadi 422; `%` dan `_` di-escape; spasi tepi dipotong; `sort_by=name` casefold | 10 test di `backend/tests/test_catalog_search.py` (pada kode lama 5 gagal dan 1 error) ditambah 3 test dari review (3 gagal). Total 13 di berkas itu, ditambah 1 test PostgreSQL di `test_catalog.py` yang berjalan di CI | [52-before.txt](evidence/52-before.txt), [52-after.txt](evidence/52-after.txt), [53-before.txt](evidence/53-before.txt), [53-after.txt](evidence/53-after.txt), [54-before.txt](evidence/54-before.txt), [54-after.txt](evidence/54-after.txt) |
| [#57](https://github.com/FirmanFelixNduru/RPLWeb/issues/57) | [#67](https://github.com/FirmanFelixNduru/RPLWeb/pull/67) | Daftar merek dibatasi kategori; merek tanpa produk di kategori itu dinonaktifkan | 5 test di `p13-catalog-dock.test.cjs`; 5 gagal pada kode lama | [57-before-laptop-brands.png](evidence/57-before-laptop-brands.png), [57-before-laptop-samsung-empty.png](evidence/57-before-laptop-samsung-empty.png), [57-after-laptop-brands-scoped.png](evidence/57-after-laptop-brands-scoped.png) |
| [#58](https://github.com/FirmanFelixNduru/RPLWeb/issues/58) | [#68](https://github.com/FirmanFelixNduru/RPLWeb/pull/68) | Hasil berlabel `source: 'api' \| 'fallback'`; respons 4xx selain 404/408/429 dilempar ulang; banner fallback di wizard dan compare | 19 test di `p13-wizard-compare-58.test.cjs`; 16 gagal pada kode lama (3 menguji perilaku yang memang tidak berubah) | [58-before-wizard-fallback-390.png](evidence/58-before-wizard-fallback-390.png), [58-after-wizard-fallback-390.png](evidence/58-after-wizard-fallback-390.png), [58-before-compare-fallback-390.png](evidence/58-before-compare-fallback-390.png), [58-after-compare-fallback-390.png](evidence/58-after-compare-fallback-390.png) |

Catatan koreksi: jumlah test PR #62 pada rencana kerja tertulis "12 baru + 3
review". PR body mencatat 10 test baru dan 3 test dari review. Angka yang dipakai
di sini mengikuti PR body.

## 5. Fitur kecil

Katalog sudah memiliki dropdown urutan dan tombol Reset di dock. Karena itu,
daftar fitur disesuaikan: urutan dan reset tidak dihitung sebagai fitur baru.

| Issue | PR | Fitur | Test | Bukti |
| --- | --- | --- | --- | --- |
| [#59](https://github.com/FirmanFelixNduru/RPLWeb/issues/59) | [#69](https://github.com/FirmanFelixNduru/RPLWeb/pull/69) | Filter, pencarian, dan urutan katalog disimpan di URL: `?kategori=&merek=&harga=&cari=&urut=`. Back, Forward, dan reload mempertahankan filter. Nilai tidak valid diabaikan. | 9 test di `p13-catalog-dock.test.cjs`; termasuk tes bahwa koreksi otomatis merek memakai `replaceState`, bukan `pushState` | [59-before-url-ignored.png](evidence/59-before-url-ignored.png), [59-after-url-restored.png](evidence/59-after-url-restored.png), [59-after-reload-keeps-filters.png](evidence/59-after-reload-keeps-filters.png) |
| [#60](https://github.com/FirmanFelixNduru/RPLWeb/issues/60) | [#70](https://github.com/FirmanFelixNduru/RPLWeb/pull/70) | Bagikan perbandingan lewat `/compare?ids=...`. ID tidak dikenal dan duplikat diabaikan dengan pesan. Maksimal 4. Urutan kolom mengikuti urutan ID. Tampilan bersama bersifat read-only dan tidak mengubah dock pengunjung. | 21 test di `p13-wizard-compare-60.test.cjs` | [60-before-ids-ignored-360.png](evidence/60-before-ids-ignored-360.png), [60-before-ids-ignored-1280.png](evidence/60-before-ids-ignored-1280.png), [60-after-shared-360.png](evidence/60-after-shared-360.png), [60-after-copied-360.png](evidence/60-after-copied-360.png), [60-after-copied-1280.png](evidence/60-after-copied-1280.png), [60-after-clipboard-failed-360.png](evidence/60-after-clipboard-failed-360.png) |
| [#61](https://github.com/FirmanFelixNduru/RPLWeb/issues/61) | [#66](https://github.com/FirmanFelixNduru/RPLWeb/pull/66) | Tombol "Salin hasil" menyalin ringkasan wizard sebagai teks. Fungsi murni di `frontend/src/lib/wizardSummary.js`. Konfirmasi lewat `aria-live`. Bila Clipboard API gagal, teks tampil di textarea readonly yang terpilih otomatis. | 7 test di `p13-wizard-compare-61.test.cjs`; 7 gagal pada kode lama | [61-before-results-390.png](evidence/61-before-results-390.png), [61-after-copied-390.png](evidence/61-after-copied-390.png), [61-after-clipboard-failed-390.png](evidence/61-after-clipboard-failed-390.png) |

## 6. Hasil verifikasi

### Gate dan CI

| Pemeriksaan | Sebelum P13 | Sesudah P13 | Sumber |
| --- | --- | --- | --- |
| Frontend `npm run test:ci` | 208 passed, 0 failed, 0 skipped | 288 passed, 0 failed, 0 skipped | Log CI run [46697379931](https://github.com/FirmanFelixNduru/RPLWeb/actions/runs/46697379931) (baseline), [46802931649](https://github.com/FirmanFelixNduru/RPLWeb/actions/runs/46802931649) (sesudah) |
| Backend di CI (PostgreSQL) | 471 run, 0 failed, 0 skipped | 496 run, 0 failed, 0 skipped | Log CI yang sama. Tiga modul PostgreSQL berjalan di CI |
| Lint | - | 0 error (8 warning `no-img-element` yang sudah ada sebelumnya) | `npm run lint` pada pohon gabungan 9 PR dan pada PR #69 |
| Build | - | Berhasil | Job "Build tested commit" hijau |

- CI `develop` untuk commit `ceaa531`:
  [46802931649](https://github.com/FirmanFelixNduru/RPLWeb/actions/runs/46802931649), hijau.
- CI `main` untuk commit `b4bb0da`:
  [46804411894](https://github.com/FirmanFelixNduru/RPLWeb/actions/runs/46804411894), hijau.
- Run `develop` untuk commit `b4bb0da`
  ([46805530460](https://github.com/FirmanFelixNduru/RPLWeb/actions/runs/46805530460))
  dari penyelarasan `develop` dengan `main`, hijau.

### Rilis

- Release [v1.3.0](https://github.com/FirmanFelixNduru/RPLWeb/releases/tag/v1.3.0)
  dipublikasikan 2 Desember 2026 pukul 03:50 UTC, dari PR #71 (`develop` → `main`).

### Verifikasi produksi

Semua pemeriksaan di bawah dijalankan pada 2 Desember 2026, setelah rilis v1.3.0
dan setelah Render men-deploy `main`. Kolom "Lingkungan" menyebut tempat uji
browser: Production (`comparebuy-livid.vercel.app`) atau Preview (build `develop`
yang kodenya sama dengan `main`).

| Pemeriksaan | Hasil |
| --- | --- |
| `GET /api/products?search=a%00b` | 200 (sebelumnya 503) |
| `GET /api/products?brand=%00` | 200 (sebelumnya 503) |
| `GET /api/products?tags=a%00b` | 200 (sebelumnya 503) |
| `GET /api/products/sm-001%00` | 400 |
| `GET /api/products?search=%25` | total 0 |
| `GET /api/products?search=_` | total 0 |
| `GET /api/products?brand=sam%25` | total 0 |
| `GET /api/products?search=%20%20iphone%20%20` | total 1 (iPhone 15 Pro Max) |
| `GET /api/products?sort_by=name` | urutan casefold: True; urutan ASCII: False |
| `POST /api/compare` untuk sm-001, sm-004, sm-005 | storage: pemenang sm-004. refresh_rate: seri ketiganya. gpu: tanpa pemenang |
| Browser (Preview): wizard TWS, budget | Slider reset ke Rp1.000.000–Rp2.500.000 |
| Browser (Production): dock dua tab | Kedua tab berakhir dengan 2 dari 4 produk di `localStorage` dan di indikator dock |
| Browser (Production): modal setelah tab Garansi | Produk berikutnya terbuka di Spesifikasi; tombol berlabel "Hapus dari Dock" |
| Browser (Production): dock penuh (4/4) | 16 tombol tambah nonaktif, dengan pesan inline tanpa `alert()` |
| Browser (Preview): kategori Laptop | ASUS, Apple, Lenovo aktif; Samsung nonaktif; badge "Kategori: Laptop" |
| Browser (Preview): URL `?kategori=laptop&urut=price_asc` | Kategori laptop dan urut harga dipulihkan, 5 produk |
| Browser (Preview): `/compare?ids=sm-005,sm-001,zz-999,sm-001` | 2 produk dengan urutan ID, pesan ID diabaikan, tombol Salin tautan ada, tanpa tombol hapus |
| Browser (Production): wizard saat `fetch` ke API diblokir di tab uji | Banner `role="status"` "Layanan rekomendasi tidak tersedia atau menolak sementara..." tampil |
| Browser (Production): "Salin hasil" (tinggi 44 px) | Teks berisi kategori, budget, skenario, dan 3 peringkat rupiah id-ID; konfirmasi "Hasil disalin ke clipboard." (`writeText` di-stub) |

## 7. Review dan kualitas proses

- Alur tiap tugas: issue → branch → PR → CI → review oleh agen reviewer → merge.
- Reviewer menemukan tiga cacat nyata sebelum merge. Ketiganya diperbaiki dan
  ditutup dengan tes:
  - PR #62: `tags` masih sampai ke SQL dengan karakter NUL.
  - PR #69: `pushState` pada URL yang dikoreksi otomatis membuat tombol Back
    terjebak.
  - PR #70: tombol hapus di tampilan bersama diam-diam menghapus produk dari dock
    pengunjung. Selain itu ID tak dikenal tampil tanpa batas dan terjadi request
    yang tidak perlu.
- PR frontend A/B dirantai untuk menghindari konflik. PR #67 dibuat di atas #65
  karena keduanya memakai berkas tes baru yang sama.
- Pemeriksaan lintas PR sebelum merge: menggabungkan 9 PR di pohon sementara
  menghasilkan 0 konflik.

## 8. Temuan lanjutan dan batasan

1. **Lima bug yang ditunda** (BUG-01, 02, 04, 13, 15) sebagaimana bagian 3.
2. **`extractNum` ganda di `frontend/src/lib/api.js`.** Fallback lokal masih
   memakai logika highlight lama untuk refresh rate dan storage. Ini hanya
   berdampak saat API tidak tersedia.
3. **`product_ids` pada `POST /api/compare` belum dibersihkan dari NUL.**
4. **Temuan UI Wave 3 yang belum diperbaiki:** UI-03 (slider anggaran meluap pada
   360 px), UI-06 (kilatan tema gelap), UI-07 (kontras), UI-08 (target sentuh),
   UI-09 (state error), UI-11 (copy "Live Scraping"), UI-12 (level heading),
   UI-14 (URL gambar rusak), UI-15 (polish).
5. **Token Vercel:** `VERCEL_TOKEN` kedaluwarsa sekitar 19 Desember 2026. Rotasi
   ada pada [HowToRun](../HowToRun.md#rotasi-vercel_token).
6. **Satu pengamatan yang tidak terulang:** sekali, panel katalog menampilkan
   "0 Produk" untuk `?kategori=laptop` tepat setelah cold load di Preview. Empat
   percobaan berikutnya tidak bisa mereproduksinya.

## 9. Cara mereproduksi

Pemeriksaan API (ganti host bila menguji Preview atau lokal):

```bash
curl -s -o /dev/null -w "%{http_code}\n" "https://comparebuy-api.onrender.com/api/products?search=a%00b"
curl -s -o /dev/null -w "%{http_code}\n" "https://comparebuy-api.onrender.com/api/products?brand=%00"
curl -s -o /dev/null -w "%{http_code}\n" "https://comparebuy-api.onrender.com/api/products?tags=a%00b"
curl -s -o /dev/null -w "%{http_code}\n" "https://comparebuy-api.onrender.com/api/products/sm-001%00"
curl -s "https://comparebuy-api.onrender.com/api/products?search=%25"
curl -s "https://comparebuy-api.onrender.com/api/products?sort_by=name&per_page=100"
curl -s -X POST "https://comparebuy-api.onrender.com/api/compare" -H "Content-Type: application/json" -d '{"product_ids":["sm-001","sm-004","sm-005"]}'
```

URL browser untuk diuji di produksi:

- Katalog dengan state dari URL: `https://comparebuy-livid.vercel.app/catalog?kategori=laptop&urut=price_asc`
- Perbandingan bersama: `https://comparebuy-livid.vercel.app/compare?ids=sm-005,sm-001,zz-999,sm-001`
- Wizard: `https://comparebuy-livid.vercel.app/wizard`. Pilih kategori TWS, ubah
  budget, lalu kembali ke kategori lain dan periksa nilai budget.

Gate lokal dari root repositori:

```powershell
npm ci --prefix frontend --no-audit --no-fund
npm run test:ci --prefix frontend
npm run lint --prefix frontend
$env:PYTHONUTF8 = "1"
cd backend
python -m unittest discover -s tests -t . -p "test_*.py"
```

Tes PostgreSQL butuh `TEST_DATABASE_URL`; tanpa variabel itu, tiga modul di-skip
secara lokal dan dijalankan di CI.

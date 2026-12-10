# Menjalankan dan menguji CompareBuy

Diperbarui 26 November 2026 berdasarkan kode versi 1.1.0. Perintah PowerShell
berikut dimulai dari root repository `CompareBuy`, bukan path komputer tertentu.
Hasil pengujian P11 adalah bukti historis; panduan ini tidak menyatakan deployment
atau seluruh pengujian telah diperiksa ulang pada tanggal pembaruan dokumentasi.

## Prasyarat

- Node.js **24.x**, sesuai `frontend/package.json` dan workflow P11; npm bawaan Node.
- Python **3.12** sebagai acuan runtime Docker backend; gunakan virtual environment.
- PostgreSQL untuk penggunaan database dan pengujian integrasi PostgreSQL.
- Git; GitHub CLI hanya diperlukan untuk memeriksa workflow/release.

Periksa runtime dengan `node --version`, `npm --version`, dan `python --version`.
Database produksi sudah diimplementasikan melalui SQLAlchemy dan Alembic.

## Backend lokal dengan PostgreSQL

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Jangan menimpa `.env` yang sudah berisi konfigurasi. Buat database lokal
`comparebuy` melalui PostgreSQL, lalu isi `backend/.env`:

```env
APP_ENV=development
ALLOW_CATALOG_FALLBACK=false
ALLOWED_ORIGINS=http://localhost:3000
DATABASE_URL=postgresql://USER:PASSWORD@localhost:5432/comparebuy
```

Ganti kredensial dengan milik database lokal, kemudian dari folder `backend`:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe seed.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Seeder mengisi katalog awal secara idempotent. Migrasi ada di `backend/migrations/`.
Gunakan URL PostgreSQL lokal, bukan database produksi, untuk setup pengembangan.

- Dokumentasi API: http://localhost:8000/docs dan http://localhost:8000/redoc.
- `GET /health`: HTTP 200 dengan `database=connected` saat database tersedia.
- Tanpa database dan tanpa izin fallback, readiness mengembalikan HTTP 503.
  Root `/` berisi metadata layanan dan bukan pengganti pemeriksaan readiness.

## Backend lokal tanpa PostgreSQL

Fallback katalog backend hanya diizinkan secara eksplisit untuk development/test.
Untuk demo lokal tanpa persistensi, gunakan konfigurasi berikut:

```env
APP_ENV=development
ALLOW_CATALOG_FALLBACK=true
DATABASE_URL=
ALLOWED_ORIGINS=http://localhost:3000
```

Lewati migrasi dan seed pada mode ini. Health check menjadi HTTP 200 dengan
`status=degraded`, `database=disconnected`, dan `fallback=enabled`.
Di produksi fallback katalog backend dilarang, termasuk saat `RENDER=true`.
Mengosongkan `DATABASE_URL` saja tidak otomatis mengaktifkan fallback. Database
produksi yang gagal tidak boleh diam-diam diganti dataset memori.

Fallback katalog **frontend** berbeda: klien dapat menampilkan dataset lokal
ketika API gagal, dengan pemberitahuan sumber data. Fallback harga marketplace
juga berbeda: penawaran acuan bukan bukti harga/ketersediaan live.

## Frontend lokal

Buka terminal kedua dari root repository:

```powershell
cd frontend
Copy-Item .env.example .env.local
npm ci --no-audit --no-fund
npm run dev
```

Isi `frontend/.env.local` dengan `NEXT_PUBLIC_API_URL=http://localhost:8000`.
Buka http://localhost:3000. Jika memakai `127.0.0.1` sebagai origin browser,
tambahkan origin yang sama ke `ALLOWED_ORIGINS`; origin ini berbeda dari localhost.
Perubahan variabel `NEXT_PUBLIC_*` memerlukan restart dev server atau build ulang.

## Unit test dan build frontend

Dari root repository:

```powershell
npm run test:ci --prefix frontend
npm run lint --prefix frontend
npm run build --prefix frontend
```

Gate P11 mensyaratkan minimal 200 test, semuanya passed, tanpa failed, skipped,
cancelled, atau todo. Hasil disimpan di `frontend/reports/` sebagai JSON, TAP,
dan JUnit. `npm test --prefix frontend` menjalankan suite tanpa gate jumlah P11.
Jumlah halaman build dan jumlah test mengikuti hasil eksekusi, bukan angka lama
yang ditulis tetap. Lint sudah memakai `frontend/eslint.config.mjs`.

## Pengujian backend

Gunakan terminal khusus pengujian dari folder `backend`. `tests/__init__.py`
memasang guard untuk mencegah pemakaian database development/production.
Untuk tes tanpa database:

```powershell
$env:DATABASE_URL=''
$env:TEST_DATABASE_URL=''
$env:APP_ENV='test'
$env:ALLOW_CATALOG_FALLBACK='true'
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -p 'test_*.py' -v
```

Modul integrasi yang membutuhkan PostgreSQL dapat **SKIP**; laporkan jumlah
skipped terpisah, jangan menyebut semuanya passed. Tidak ada jaminan jumlah
backend tetap 228 seperti laporan MVP lama.

Untuk integrasi, buat database PostgreSQL khusus yang **kosong**, misalnya
`comparebuy_test`, berbeda dari database development/production. Jangan jalankan
`seed.py` ke database ini: `tests.test_catalog` menolak database yang sudah
berisi produk/brand/tag. Contoh pada terminal test (sama seperti CI):

```powershell
$env:PYTHONUTF8='1'
$env:TEST_DATABASE_URL='postgresql://USER:PASSWORD@localhost:5432/comparebuy_test'
$env:DATABASE_URL=$env:TEST_DATABASE_URL
.\.venv\Scripts\python.exe -m alembic upgrade head
$env:DATABASE_URL=''
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -p 'test_*.py'
.\.venv\Scripts\python.exe -m tests.test_api
```

Migrasi di atas menulis **hanya ke database test yang ditentukan**.
`tests.test_catalog` menggunakan fixture transaksi rollback dan memerlukan
`TEST_DATABASE_URL`; baca prasyarat modul tersebut. Dengan `TEST_DATABASE_URL`
yang valid, hasil yang diharapkan adalah 0 failed dan 0 skipped. Skrip smoke API berada di
`backend/tests/test_api.py`, bukan `backend/test_api.py`.

### Backend di CI

Job `backend-tests` di `.github/workflows/p11.yml` menjalankan suite yang sama
pada Python 3.12 dengan service `postgres:18` lokal job (database
`comparebuy_test`, password dummy `postgres`, bukan secret), lalu
`alembic upgrade head` dan `unittest discover`. Job gagal bila ada test yang
failed, error, **atau skipped**, dan mencetak `run/passed/failed/skipped` di log
serta job summary. `build` (dan deploy) membutuhkan `unit-tests` dan
`backend-tests` hijau.

## Deployment dan diagnosis

Frontend P11 memakai [workflow GitHub Actions](../.github/workflows/p11.yml):
unit test/lint ? build ? deploy prebuilt ? smoke commit/route/bundle.
`frontend/vercel.json` menonaktifkan deployment langsung dari push Git.
Push `develop` menghasilkan Preview; `main` menghasilkan produksi (`v1.0_dev`/`V1.1` adalah arsip P11).
Konfigurasi secret, variable publik API, bukti gagal/hijau, dan rotasi token ada
pada [laporan P11](p11/README.md). Backend Render dikelola terpisah; workflow
tersebut tidak men-deploy backend.

- Database gagal: periksa koneksi, migrasi, dan readiness `/health`; produksi
  mengembalikan 503 alih-alih fallback katalog backend.
- CORS: pastikan origin frontend tepat ada di `ALLOWED_ORIGINS` atau cocok dengan
  `ALLOWED_ORIGIN_REGEX` (lihat subbagian berikut); restart backend.
- Katalog fallback frontend: periksa request API, URL publik saat build, respons
  HTTP, serta CORS. Fallback bukan bukti integrasi backend berhasil.
- Harga fallback: periksa `source`; respons backend fallback tidak memakai
  timestamp tangkapan live. Bentuk metadata fallback frontend dapat berbeda.
- Port terpakai: periksa proses milik server proyek dan hentikan hanya instance
  yang memang Anda jalankan; jangan menghentikan proses lain tanpa identifikasi.

### Rotasi VERCEL_TOKEN

Job `build` dan `deploy` diawali `scripts/p11/check-vercel-token.sh`, yang
memanggil `GET https://api.vercel.com/v5/user/tokens/current` (token hanya di
header, tidak pernah dicetak). Secret kosong, HTTP 401/410, atau HTTP 403
dengan `invalidToken: true` menggagalkan job dengan `::error::` yang jelas.
Status lain (mis. 404 bila metadata token tidak tersedia, atau error jaringan)
hanya memunculkan `::warning::` dan perintah `vercel` berikutnya yang
menentukan. Token valid yang kedaluwarsa ≤ 7 hari lagi memunculkan `::warning::`. Token saat ini dibuat
±19 Nov 2026 (30 hari) → **kedaluwarsa ±19 Des 2026**. Rotasi (owner saja):

1. Vercel Dashboard → Account Settings → Tokens → *Create Token*: nama mis.
   `comparebuy-github-actions`, scope = akun/team pemilik proyek `comparebuy`,
   pilih masa berlaku (catat tanggalnya). Salin nilai sekali; jangan tempel di
   issue, commit, chat, atau log.
2. GitHub repo → Settings → Secrets and variables → Actions → `VERCEL_TOKEN` →
   *Update secret* → tempel nilai baru.
3. Actions → workflow P11 → jalankan ulang run `develop` terakhir (atau *Run
   workflow* pada `develop`).
4. Verifikasi: langkah *Validate VERCEL_TOKEN* lulus (mencetak `VERCEL_TOKEN
   valid ... kedaluwarsa <tanggal>` atau peringatan metadata tidak tersedia),
   lalu deploy Preview dan smoke hijau.
5. Hapus token lama di Vercel, lalu perbarui tanggal kedaluwarsa di bagian ini
   dan di `docs/PROJECT_CONTEXT.md` §3.

### CORS backend (Render)

Backend membaca dua variabel environment:

- `ALLOWED_ORIGINS`: daftar origin persis, dipisah koma (spasi dan entri kosong
  diabaikan). Default `http://localhost:3000`; `http://localhost:3000` dan
  `http://localhost:3001` selalu diizinkan untuk pengembangan.
- `ALLOWED_ORIGIN_REGEX` (opsional): regex ber-anchor untuk origin Preview Vercel
  proyek ini. Bila kosong/tidak diset, tidak ada regex dan hanya origin persis
  yang diizinkan. Regex yang tidak valid diabaikan (diperlakukan seperti
  tidak diset) dan backend menulis peringatan ke log. Wildcard seperti
  `https://*.vercel.app` tidak didukung Starlette dan **tidak boleh** dipakai;
  regex harus dibatasi pada nama proyek dan scope Vercel.

Nilai yang direkomendasikan di Render (diisi manual oleh owner). `ALLOWED_ORIGINS`
yang sudah ada di Render harus dipertahankan; tambahkan origin Production hanya
bila belum ada (pisahkan dengan koma), jangan menimpa nilai lama:

```env
ALLOWED_ORIGINS=https://comparebuy-livid.vercel.app
ALLOWED_ORIGIN_REGEX=^https://comparebuy-[a-z0-9]+-firmanfelixnduru\.vercel\.app$
```

URL Preview yang dibuat `vercel deploy --prebuilt` berbentuk
`https://comparebuy-<hash>-firmanfelixnduru.vercel.app` dan berubah tiap deploy,
sehingga regex di atas yang dipakai, bukan daftar URL. Origin Vercel lain
(proyek atau scope berbeda) tetap ditolak. Cek dengan preflight:

```bash
curl -si -X OPTIONS -H "Origin: https://comparebuy-<hash>-firmanfelixnduru.vercel.app" \
  -H "Access-Control-Request-Method: GET" https://comparebuy-api.onrender.com/api/products
```

Respons yang benar berisi header `access-control-allow-origin` dengan origin tersebut.

Lihat [indeks dokumentasi](README.md), [deskripsi aplikasi](deskripsi-aplikasi.md),
[hasil QA terdahulu](qa/README.md), dan [bukti rilis P11](p11/README.md).

### Ulasan eksternal (review nyata)

Tab "User Experience & Review" dan halaman perbandingan membaca
`GET /api/products/{product_id}/external-reviews` (filter `platform`, `language`,
`limit` 1-50). Data kurasi ada di `backend/app/data/external_reviews_seed.json`
(8 ulasan YouTube dan GSMArena untuk `sm-001` dan `sm-002`). Tanpa API key.

Aturan data: `source_url` harus `https://` dan hostname persis ada di daftar domain
platform yang sama (`backend/app/services/external_reviews.py`), teks dibersihkan dari
HTML dan karakter kontrol, `excerpt` 10-400 karakter. Daftar domain frontend
(`frontend/src/lib/externalReviews.js`) harus tetap sama dengan backend.

Langkah di Render/produksi (diisi manual oleh owner, memakai `DATABASE_URL` produksi):

```bash
python -m alembic upgrade head   # membuat tabel external_reviews (migrasi 004)
python seed.py                   # idempotent; menambah/memperbarui 8 ulasan kurasi
```

Sebelum langkah itu dijalankan, endpoint mengembalikan 503 dan UI menampilkan
"Ulasan dari platform belum bisa dimuat" (tidak ada data karangan). Menambah ulasan
baru: tambahkan entri ke file seed (URL diverifikasi manual), jalankan `seed.py`.
Rencana lanjutan (Tahap 2: YouTube Data API v3 dengan `YOUTUBE_API_KEY`) belum dikerjakan.

### Harga real-time (SWR snapshot PostgreSQL)

`GET /api/prices/{product_id}` kini membaca snapshot terbaru dari PostgreSQL lebih dulu
(tahan Render spin-down), lalu:

- **segar** (umur <= `PRICE_SNAPSHOT_TTL_HOURS`, default 168 jam): dikembalikan langsung;
- **lama**: dikembalikan langsung dengan label "data lama, sedang diperbarui" sambil satu
  refresh berjalan di latar belakang (jika ada provider; jika tidak, scraper lama dicoba);
- **belum ada**: provider dicoba dulu, lalu scraper marketplace lama (`price_cache`).

Snapshot berstatus `fallback` tidak pernah dianggap data live. Sumber snapshot: `scraped`,
`serpapi`, `brand_jsonld`, `fallback` (migrasi `005_realtime_sources` memperluas CHECK).

Provider (`backend/app/services/price_providers.py`):

- **SerpAPI Google Shopping** (`gl=id`, `hl=id`, `currency=IDR`). Aktif hanya bila
  `SERPAPI_API_KEY` diisi; tanpa key dilewati tanpa error. Anggaran `SERPAPI_MONTHLY_BUDGET`
  (default 220 dari 250 gratis/bulan) dihitung dari snapshot bulan berjalan di DB dan
  hitungan proses; hitungan DB hanya mencatat panggilan yang menghasilkan penawaran.
  Aksesori, cicilan, varian berbeda, dan tautan non-https ditolak. Key tidak pernah dicatat di log.
- **Brand JSON-LD**: harga resmi `samsung.com/id` dari `ItemList`/`Offer` IDR publik
  (tanpa key, tanpa bypass anti-bot). Brand diambil dari kata pertama nama produk; hanya
  nama yang persis sama yang dicocokkan (varian "(Samsung.com only)" dilewati).
- Saat `APP_ENV=test`, provider tidak pernah melakukan HTTP.

### Sinkronisasi ulasan real-time (GitHub Actions)

Workflow `.github/workflows/realtime-sync.yml` berjalan tiap 12 jam (`0 */12 * * *`) dan
lewat `workflow_dispatch`. Ia menjalankan `backend/scripts/sync_realtime_feeds.py`: 4 feed Atom
YouTube (GadgetIn, Jagat Review, DKID, DroidLime) dan 3 RSS (GSMArena, Jagat Review, YangCanggih),
mencocokkan judul (harus berisi kata ulasan seperti review/ulasan/hands-on dan tepat satu produk
katalog) lalu menambah baris `external_reviews` baru. Baris yang sudah ada tidak pernah diubah
(kurasi manual aman). Domain baru yang diizinkan: `jagatreview.com`, `yangcanggih.com`.

Perlu diisi owner:

| Di mana | Nama | Keterangan |
| --- | --- | --- |
| GitHub Secrets (repo) | `DATABASE_URL` | URL PostgreSQL produksi; tanpa ini workflow hanya mencetak notice dan selesai hijau |
| Render env | `SERPAPI_API_KEY` | Opsional; tanpa ini harga hanya dari JSON-LD brand dan scraper lama |
| Render env | `SERPAPI_MONTHLY_BUDGET`, `PRICE_SNAPSHOT_TTL_HOURS` | Opsional (default 220 dan 168) |

Urutan produksi: deploy backend, jalankan `python -m alembic upgrade head` (migrasi 005) **sebelum**
workflow pertama dan sebelum `python seed.py`.

### Katalog modular

Produk tambahan ada di `backend/app/data/catalog_batches/*.json` (format `{"products": [...]}`,
skema `Product`) dan dimuat otomatis oleh `app/data/catalog_loader.py` (divalidasi ketat; ID ganda
ditolak). Batch 1 dan 2 berisi 28 produk baru (total katalog 48). Untuk
batch berikutnya: taruh file JSON baru di folder itu, tambahkan ulasan kurasinya ke
`external_reviews_seed.json`, lalu jalankan `python seed.py` (idempoten). Katalog frontend statis
(`frontend/src/data/products.js`) belum memuat produk batch; produk batch tampil lewat API.

### Pre-warm snapshot harga dan diagnosis provider (v1.5.1)

- `GET /health` menampilkan `price_providers`: `serpapi_configured` (true bila `SERPAPI_API_KEY` terbaca, key tidak pernah
  ditampilkan), `brand_jsonld`, `legacy_html_scraper` dan `snapshot_ttl_hours`. Cek ini dulu bila harga masih "fallback".
- Brand JSON-LD Samsung kini memakai halaman smartphone, tablet, jam tangan dan audio `samsung.com/id`.
- Tanpa data live, produk katalog mendapat tiga penawaran acuan (Tokopedia, Shopee, Lazada: harga katalog, tautan pencarian,
  `source: fallback`) secara instan. Scraper HTML lama hanya aktif bila `ENABLE_LEGACY_HTML_SCRAPER=true`.
- `python scripts/sync_realtime_prices.py [--force]` (dari folder `backend`, butuh `DATABASE_URL`) mengisi snapshot untuk semua
  produk; yang masih segar dilewati. Workflow `realtime-sync.yml` menjalankannya setelah sinkronisasi ulasan. Secret
  `SERPAPI_API_KEY` di GitHub bersifat opsional; tanpa itu hanya Brand JSON-LD yang dipakai.

### Aturan akurasi penawaran harga (v1.5.2)

- Satu baris per marketplace (nama dinormalkan, termurah yang lolos). Penawaran SerpAPI/brand tidak dicampur fallback.
- Listing SerpAPI ditolak bila bekas/aksesoris, kapasitas atau ukuran berbeda dari konfigurasi dasar, merchant luar negeri,
  atau harga di bawah 72% / di atas 135% harga katalog. Snapshot lama disaring saat dibaca (merchant, rentang harga, duplikat);
  judul listing tidak disimpan, jadi filter judul dan konfigurasi hanya berlaku saat pengambilan baru.

# Arsitektur Folder CompareBuy

Dokumen ini menjelaskan susunan folder repositori CompareBuy, alur request dari browser sampai database, alasan pemisahan folder, alternatif yang ditolak, dan utang teknis yang diketahui. Struktur backend di sini adalah hasil refactor Issue #20.

## 1. Ringkasan

CompareBuy adalah aplikasi katalog, wizard rekomendasi, dan perbandingan produk elektronik. Frontend Next.js (`frontend/`) memanggil API FastAPI (`backend/`) yang membaca PostgreSQL. Router katalog dan perbandingan memanggil repository secara langsung dan memegang keputusan fallback; logika skor dan harga berada di `services/`. Pemisahan ini membuat aturan bisnis, akses data, dan kontrak HTTP dapat diuji dan diubah secara terpisah.

## 2. Pohon Folder

Tanda `(lama: ...)` menunjukkan lokasi sebelum refactor.

```text
RPLWeb/
├── .github/workflows/        CI/CD. p11.yml: unit test FE -> build -> deploy Vercel -> smoke test
├── backend/                  API FastAPI, SQLAlchemy, Alembic, PostgreSQL
│   ├── app/
│   │   ├── main.py           Entry point FastAPI: CORS, middleware, registrasi router, lifespan worker
│   │   ├── routers/          Endpoint HTTP (/api/products, /api/score, /api/compare, /api/prices/{id})
│   │   ├── services/         Logika bisnis: scoring.py, price_service.py (cache harga), scraper.py, scrape_worker.py (proses terpisah untuk scraping)
│   │   ├── repositories/     Akses data: catalog_repo.py, price_repo.py (query SQLAlchemy)
│   │   ├── entities/         Model ORM SQLAlchemy (tabel PostgreSQL)
│   │   ├── schemas.py        Skema Pydantic untuk request/response API (lama: models.py)
│   │   ├── core/db.py        Engine, SessionLocal, get_db, aturan fallback dan produksi (lama: app/db.py)
│   │   ├── data/fallback_catalog.py  Katalog cadangan in-memory (lama: app/products.py, ~1.383 baris)
│   │   └── security/         Rate limiter, IP klien tepercaya, middleware skema Render
│   ├── migrations/           Alembic: versi skema database (001-003)
│   ├── tests/                Unit test dan test integrasi PostgreSQL (unittest)
│   ├── seed.py               Pengisian data awal ke database
│   ├── alembic.ini           Konfigurasi Alembic
│   ├── requirements.txt      Dependensi Python
│   └── Dockerfile, Procfile, railway.json   Konfigurasi container/deploy backend
├── docs/                     Dokumentasi: panduan (HowToRun, deskripsi aplikasi), laporan P11, QA, arsip tugas
├── frontend/                 Aplikasi Next.js 16 + React 19 (deploy ke Vercel)
│   ├── src/app/              App Router: halaman /, /catalog, /wizard, /compare, layout global, globals.css
│   ├── src/components/       Komponen UI per fitur:
│   │   ├── catalog/          Kartu produk, filter, pencarian
│   │   ├── compare/          ComparisonMatrix.js (matriks perbandingan)
│   │   ├── wizard/           Langkah-langkah wizard rekomendasi dan hasilnya
│   │   ├── product/          Modal detail produk dan tab spesifikasi, garansi, ulasan, nilai
│   │   ├── layout/           Navbar, footer, dock mengambang
│   │   └── ui/               Komponen kecil yang dipakai ulang (harga, skor, tema)
│   ├── src/context/          State global: CompareContext (daftar bandingan), ThemeContext (tema)
│   ├── src/lib/              Logika non-UI: api.js (klien API), catalogScore.js, useModalDialog.js
│   ├── src/data/             products.js: katalog frontend untuk fallback sisi klien (~1.519 baris)
│   ├── tests/                Test Node (catalog, lifecycle, p11) dan helpers/
│   ├── scripts/              run-unit-tests.cjs (runner gate 200 test), write-version.cjs
│   ├── public/               Aset statis
│   └── package.json, eslint.config.mjs, next.config.js, vercel.json   Konfigurasi tooling
└── scripts/p11/              Skrip bukti rilis: verify-build.cjs, smoke.cjs, capture.py, prepare-public-env.cjs
```

## 3. Alur Request

Frontend mengambil URL API dari `NEXT_PUBLIC_API_URL` (`frontend/src/lib/api.js`, dengan default `http://localhost:8000`). Semua pemanggilan memakai prefix `/api` yang didefinisikan di setiap router. Rute yang dipanggil klien: `GET /api/products`, `POST /api/score`, `POST /api/compare`, dan `GET /api/prices/{id}`.

```mermaid
sequenceDiagram
    autonumber
    actor U as Browser
    participant FE as Next.js (Vercel)
    participant R as FastAPI Router
    participant S as Service
    participant RP as Repository
    participant DB as PostgreSQL
    participant FB as Fallback katalog
    participant W as Scrape worker (proses terpisah)
    participant M as Marketplace

    U->>FE: Buka halaman (/catalog, /wizard, /compare)
    FE->>R: GET/POST ${NEXT_PUBLIC_API_URL}/api/...
    R->>R: Validasi skema (schemas.py)
    R->>RP: Minta data katalog (catalog_repo)
    RP->>DB: Query SQLAlchemy (entities)
    alt DB tersedia
        DB-->>RP: Baris produk
        RP-->>R: Entitas
        opt Endpoint /api/score
            R->>S: calculate_scores(products=...)
            S-->>R: Skor
        end
        R-->>FE: 200 JSON
    else DB gagal, fallback diizinkan (dev, ALLOW_CATALOG_FALLBACK=true)
        R->>FB: get_products_by_category / get_product_by_id
        FB-->>R: Data fallback backend
        R-->>FE: 200 JSON bertanda fallback
    else DB gagal, produksi (fallback dilarang)
        R-->>FE: 503 / 404
    end
    FE->>FE: Jika request gagal, api.js memakai PRODUCTS dari frontend/src/data/products.js (sumber: fallback)
    FE-->>U: Render UI

    U->>FE: Buka harga live (GET /api/prices/{id})
    FE->>R: GET /api/prices/{id} (rate limit)
    R->>S: price_service (cache, single flight)
    S->>W: Jalankan scraping di proses terpisah
    W->>M: Ambil harga
    M-->>W: Harga
    W-->>S: Hasil tervalidasi
    S->>RP: save_price_snapshot (price_repo)
    RP->>DB: INSERT snapshot harga
    S-->>R: PriceResponse
    R-->>FE: 200 JSON, atau 503 bila worker sibuk/timeout
```

Catatan verifikasi terhadap kode:

- Router `catalog`, `scoring`, `compare`, dan `prices` memakai `prefix="/api"`, dan dipasang di `main.py`.
- `catalog`, `scoring`, `compare`, dan `prices` mengambil sesi database lewat `get_db` dari `core/db.py`. Jika sesi tidak tersedia, mereka memeriksa `is_fallback_allowed()`. Dalam produksi fungsi ini selalu `False`, sehingga backend mengembalikan 503 dan tidak memakai katalog cadangan.
- Fallback sisi klien (`api.js`) adalah jalur yang berbeda: ia aktif ketika pemanggilan API gagal, apa pun penyebab di backend, dan data yang tampil diberi label `fallback`.
- Scraper menyimpan snapshot harga lewat `repositories/price_repo.py` (impor lazy dari `scraper.py`).

## 4. Alasan Pemisahan

| Folder | Alasan |
| --- | --- |
| `routers/` | Menangani HTTP: path, kode status, dependency seperti rate limit, serta keputusan fallback (`is_fallback_allowed`). Router memanggil repository secara langsung; query dan aturan skor tetap di luar router, sehingga endpoint mudah diuji dengan `TestClient`. |
| `services/` | Tempat aturan bisnis: skor rekomendasi, cache dan deduplikasi harga, scraping. Layanan tidak tahu tentang HTTP, sehingga bisa dipanggil dari test atau worker. |
| `repositories/` | Satu-satunya tempat query SQLAlchemy. Jika skema berubah, dampaknya hanya di sini dan di `entities/`. |
| `entities/` | Model ORM yang memetakan tabel PostgreSQL. Dipisah dari skema API agar bentuk tabel dan bentuk JSON tidak saling mengunci. |
| `schemas.py` | Kontrak request/response (Pydantic). Nama `schemas.py` dipilih agar tidak tertukar dengan `entities/` (ORM), yang sebelumnya sama-sama disebut "model". |
| `core/` | Infrastruktur yang dipakai semua lapisan: engine, sesi, dan kebijakan fallback. Dipisah agar aturan produksi (fail closed) berada di satu tempat. |
| `data/` | Data statis cadangan. Dipisah dari logika agar ukuran file data tidak mengaburkan kode dan agar nanti mudah diganti dengan sumber lain. |
| `security/` | Rate limiter, penentuan IP klien tepercaya, dan middleware. Berdiri sendiri karena dipakai lintas router. |
| `migrations/` | Riwayat perubahan skema yang dikelola Alembic, terpisah dari kode aplikasi. |
| `tests/` | Test backend berada di luar paket `app/`, sehingga paket aplikasi tidak memuat kode test. |

Frontend dibagi menurut fungsi, mengikuti App Router Next.js:

- `app/` hanya berisi rute dan layout. Halaman tidak berisi logika panjang; ia menyusun komponen.
- `components/` dikelompokkan per fitur (catalog, compare, wizard, product), sehingga pekerjaan pada satu fitur tersentuh di satu folder. `ui/` berisi komponen kecil yang dipakai di banyak fitur.
- `context/` menyimpan state yang harus dibagi antar halaman (daftar perbandingan dan tema).
- `lib/` berisi logika tanpa UI: klien API dan fungsi skor. Ini memudahkan pengujian dengan `node --test` tanpa render komponen.
- `data/` dipisah dari `lib/` agar jelas bahwa itu data, bukan kode.

## 5. Alternatif yang Ditolak

- **Clean Architecture atau Hexagonal penuh** (port, adapter, use case per aksi): ditolak. Aplikasi ini kecil; lapisan tambahan akan menambah banyak file kosong tanpa mengurangi biaya perubahan yang nyata. Pemisahan router, service, dan repository sudah cukup.
- **Monorepo tooling** (Turborepo atau Nx): ditolak. Frontend (npm) dan backend (pip) sudah berjalan dengan perintah sederhana, dan CI sudah ada. Alat monorepo menambah konfigurasi dan waktu belajar tanpa manfaat yang terukur saat ini.
- **Folder berbasis fitur di backend** (`features/catalog/`, `features/prices/`, masing-masing berisi router, service, repo): ditolak. Dengan empat router dan beberapa service, struktur per lapisan lebih mudah ditelusuri. Struktur fitur baru layak bila modul bertambah banyak.
- **Memindahkan ORM ke `models.py`**: ditolak. Nama `models.py` akan membingungkan karena selama ini berisi skema Pydantic. Pemisahan `schemas.py` dan `entities/` lebih jelas.
- **Menggabungkan data katalog FE dan BE sekarang**: ditolak untuk tahap ini. Frontend memakai data untuk fallback klien dan halaman statis; menyatukannya memerlukan perubahan kontrak build dan uji, di luar lingkup refactor folder. Lihat utang teknis.

## 6. Utang Teknis

1. **`frontend/src/components/compare/ComparisonMatrix.js` (844 baris)** terlalu besar dan mencampur tampilan, logika pemilihan, dan format data. Pemecahan menjadi sub-komponen dan helper di `lib/` direncanakan setelah refactor ini.
2. **Data katalog ganda.** `frontend/src/data/products.js` (1.519 baris) dan `backend/app/data/fallback_catalog.py` (lama: `products.py`, 1.383 baris) berisi data yang harus dijaga sinkron secara manual.
3. **`scoring` bergantung pada data fallback.** `services/scoring.py` mengambil produk dari `data/fallback_catalog.py` (lewat `get_products_by_category`) pada jalur tertentu, sehingga perubahan data cadangan dapat mengubah hasil skor.
4. **Test backend tidak menjadi gerbang CI (Issue #21).** Job `build` hanya bergantung pada test frontend. Test backend, termasuk test PostgreSQL, hanya dijalankan manual.
5. **Kegagalan urutan pada `test_scrape_worker` (Issue #21).** Saat suite backend dijalankan penuh, modul ini gagal (dugaan: polusi state antar-modul test), padahal saat dijalankan sendiri semua lulus. Belum direproduksi di Linux.
6. **CORS untuk origin Preview (Issue #22).** Origin Preview belum diizinkan oleh backend, sehingga Preview memakai data fallback klien dan tidak memanggil API.

## 7. Tautan

Dokumen ini dirujuk dari [indeks dokumentasi](README.md). Konvensi kerja agen ada di [CLAUDE.md](../CLAUDE.md) dan status repositori di [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md).

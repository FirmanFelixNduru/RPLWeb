# PROJECT_CONTEXT — CompareBuy

Ringkasan riwayat, kondisi terverifikasi, dan aturan akses untuk agen. Diperbarui 2 Desember 2026.
Workspace adalah sumber kebenaran; bila file ini berbeda dengan kode, ikuti kode lalu perbarui file ini.

## 1. Produk & stack

- CompareBuy: katalog, wizard rekomendasi, dan matriks perbandingan produk elektronik (maks 4 produk) dengan harga marketplace (fallback berlabel).
- Frontend: Next.js 16.4.5 + React 19.2.9, Node 24.x (`frontend/`). Test: `node --test` (`frontend/tests/*.test.cjs`), runner CI `npm run test:ci` (gate ≥ 200, 0 failed, 0 skipped; 288 test pada v1.3.0). Lint: `eslint.config.mjs`.
- Backend: FastAPI + SQLAlchemy + Alembic + PostgreSQL (`backend/`). Test: `python -m unittest discover -s tests -t . -p "test_*.py"`. Di CI, job `backend-tests` (service PostgreSQL) menjalankan seluruh test (496 pada v1.3.0) dengan 0 skip dan menjadi syarat `build`; secara lokal tanpa `TEST_DATABASE_URL` 3 modul PostgreSQL di-skip.
- Deploy: frontend Vercel lewat GitHub Actions (`.github/workflows/p11.yml`: unit-tests → build → deploy artefak → smoke). Auto-deploy Git Vercel dimatikan. Backend Render (`comparebuy-api.onrender.com`) auto-deploy dari `main`; env CORS `ALLOWED_ORIGINS` + `ALLOWED_ORIGIN_REGEX` (Preview proyek) diisi owner.
- URL: produksi `https://comparebuy-livid.vercel.app`, API `https://comparebuy-api.onrender.com` (`/health`, `/docs`).

## 2. Riwayat tugas dosen (selesai)

1. **Bug pasca-deploy:** 10 bug nyata #5–#14 → PR #15 → diverifikasi di produksi → Closed completed. Laporan: `docs/qa/README.md`.
2. **P11:** branch `v1.0` (baseline) → `v1.0_dev` (merah 198/2, build+deploy skipped) → fix Issue #17 (skor 0 dianggap kosong) → hijau 200/200 → deploy `p11-testing` → `V1.1` + release `v1.1.0` (paket bukti ZIP). Laporan: `docs/p11/README.md`.
3. **Docs refresh:** 13 file `docs/` diperbarui (commit `8c37804`), di-merge ke `main` (`08fbca7`).
4. **Rilis `v1.2.0` (1 Des 2026):** arsitektur folder backend + `docs/ARSITEKTUR.md` (#20), CI `backend-tests` (#21), CORS Preview (#22, #28), validasi `VERCEL_TOKEN` (#23), 5 perbaikan UI/a11y (#29–#33). PR rilis #42, semua issue diverifikasi live.
5. **P13 (2 Des 2026):** review bug dan perbaikan. 15 bug ditemukan, 10 diperbaiki (issue #49–#58, PR #62–#68), 5 ditunda (BUG-01, 02, 04, 13, 15). Fitur kecil: filter katalog di URL (#59), bagikan perbandingan (#60), salin hasil wizard (#61). Rilis `v1.3.0` lewat PR #71. Laporan: `docs/p13/README.md`.

## 3. Kejadian penting

- Build CI pernah menanam placeholder `[SENSITIVE]` sebagai `NEXT_PUBLIC_API_URL` → katalog produksi diam-diam fallback. Diperbaiki PR #19 + `scripts/p11/verify-build.cjs` memeriksa bundle. Pelajaran: smoke HTTP tidak cukup, cek bundle + browser.
- Preview dulu memakai fallback katalog karena origin preview tidak di-allow CORS (entri wildcard `https://*.vercel.app` tidak didukung Starlette). Diperbaiki di `v1.2.0` lewat `ALLOWED_ORIGIN_REGEX` (#22).
- `VERCEL_TOKEN` (GitHub Secret) berumur 30 hari sejak ±19 Nov 2026 → **kedaluwarsa ±19 Des 2026**. CI memvalidasinya di awal `build`/`deploy` (#23); rotasi: `docs/HowToRun.md#rotasi-vercel_token`.
- `main` di-force-push sekali (29 Nov 2026) hanya untuk menghapus trailer atribusi; isi tidak berubah.
- Branch `feat/sec-001-nextjs-16` dan `fix/post-deploy-bugs` sudah ter-merge ke `main` (tidak ada commit unik).

## 4. Strategi branch (mulai 29 Nov 2026)

| Branch | Fungsi | Deploy |
| --- | --- | --- |
| `main` | Production (live). Tidak ada kerja langsung; hanya menerima PR dari `develop` (rilis) atau `hotfix/*` | Production |
| `develop` | Branch integrasi tim orkestra; selalu hijau CI | Preview (environment `preview`) |
| `feat/*`, `fix/*`, `refactor/*`, `docs/*`, `ci/*` | Branch pendek per tugas, dibuat dari `develop`, PR kembali ke `develop`, lalu dihapus | Tidak (hanya CI test via PR) |
| `hotfix/*` | Perbaikan darurat production dari `main`; merge ke `main` **dan** `develop` | — |
| `v1.0`, `v1.0_dev`, `V1.1` | Arsip bukti P11; dibekukan, jangan dipakai untuk kerja baru | — |

Rilis = PR `develop` → `main` (CI hijau + konfirmasi user) → tag `vX.Y.Z` + GitHub Release.
Kerja tim memakai worktree lokal yang ter-checkout di `develop`.

## 5. Aturan akun & akses

- Owner repo: GitHub `FirmanFelixNduru`, git `user.name` = `Firman Felix Nduru`. Remote: `https://github.com/FirmanFelixNduru/RPLWeb.git`.
- Mesin lokal bisa memiliki akun `gh` lain yang login (bukan collaborator → push/PR ditolak 403). Akun aktif harus `FirmanFelixNduru` sebelum aksi GitHub.
- `main` ter-checkout di worktree lokal lain; jangan checkout `main` di worktree `develop`.
- Tanpa atribusi AI di commit/PR/issue/dokumen (tidak ada `Co-Authored-By`).
- Secret (`VERCEL_TOKEN`, `DATABASE_URL`, env Render) hanya diisi manual oleh user di GitHub Secrets / Vercel / Render.

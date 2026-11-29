# CompareBuy — Aturan Agen

Baca `docs/PROJECT_CONTEXT.md` dulu. Kode adalah sumber kebenaran.

## Stack & perintah
- Frontend `frontend/` (Next.js 16, React 19, Node 24): `npm run test:ci` (gate ≥200, 0 fail, 0 skip), `npm run lint`, `npm run build`.
- Backend `backend/` (FastAPI, SQLAlchemy, Alembic, PostgreSQL): `python -m unittest discover -s tests -t . -p "test_*.py"`.
  Di Windows set `PYTHONUTF8=1`. Test PostgreSQL butuh `TEST_DATABASE_URL`.
- CI: `.github/workflows/p11.yml` (unit-tests → build → deploy → smoke). Deploy frontend hanya lewat Actions.

## Branch
- `main` = production, hanya lewat PR dari `develop` (konfirmasi user) atau `hotfix/*`. Jangan checkout `main` di worktree ini.
- `develop` = integrasi, selalu hijau. Tugas: Issue → `feat|fix|refactor|docs|ci/<issue>-<slug>` dari `develop` → PR ke `develop` (`Refs #n`) → CI hijau → review → merge → hapus branch.
- `v1.0`, `v1.0_dev`, `V1.1` = arsip P11, beku.

## Aturan mutlak
1. Commit/push hanya sebagai `FirmanFelixNduru` / `Firman Felix Nduru`. Cek `git config user.name`, `gh auth status`, `git credential fill` sebelum commit pertama. Jika tidak cocok: STOP.
2. Tanpa atribusi AI (tanpa `Co-Authored-By`, tanpa "Generated with").
3. Zero secret. `VERCEL_TOKEN`, `DATABASE_URL`, env Render diisi manual oleh user. Jangan commit `.env`, `frontend/reports/`, `docs/p11/generated/`, `p11-red-local.log`.
4. Issue/test/evidence nyata. Conventional Commits. Issue ditutup setelah verifikasi Preview/live.
5. Konfirmasi user untuk: merge ke `main`, tag/release, force-push, hapus branch non-tim, setting repo/Vercel/Render.

## Cara kerja
- **Minimal footprint:** jangan sentuh yang sudah aman (fix #5–#17, gate 200 test). Tanpa library/abstraksi baru. Pindah file pakai `git mv` di commit terpisah dari perubahan logika. Pakai ulang `frontend/scripts/run-unit-tests.cjs`, `frontend/tests/helpers`, `backend/tests/_db_guard.py`, `scripts/p11/*.cjs`.
- **Navigasi:** `graphify query|path|explain` sebelum perubahan lintas modul; `graphify update .` setelah struktur berubah. Jangan baca utuh: `package-lock.json`, `docs/p11/**`, `docs/demo.mp4`, `frontend/src/data/products.js`, `backend/app/data/fallback_catalog.py`.
- **UI** (`frontend/src/app`, `components`, CSS): audit dulu, baru perbaikan terarah. Pakai token Tailwind yang ada, cek a11y, 360 px, light/dark. Screenshot sebelum/sesudah. Jangan ganti palet tanpa persetujuan.
- **Laporan:** langsung ke inti, daftar bernomor, maks 5 item, sebut posisi wave + estimasi, tutup dengan 1 aksi berikutnya.
- **Selesai** = FE test:ci + lint + build hijau dan backend 0 failed, hasilnya ditempel di handoff.

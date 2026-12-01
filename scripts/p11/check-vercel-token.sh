#!/usr/bin/env bash
# Validasi GitHub Secret VERCEL_TOKEN sebelum perintah `vercel` dijalankan.
# Token hanya dikirim lewat header (dibaca curl dari stdin) dan tidak pernah dicetak.
# Endpoint: GET https://api.vercel.com/v5/user/tokens/current (metadata token aktif).
set -uo pipefail

doc="docs/HowToRun.md#rotasi-vercel_token"
warn_days="${VERCEL_TOKEN_WARN_DAYS:-7}"

if [ -z "${VERCEL_TOKEN:-}" ]; then
  echo "::error::VERCEL_TOKEN belum diset. Owner repo perlu menambahkan GitHub Secret VERCEL_TOKEN (lihat $doc)."
  exit 1
fi

body="$(mktemp)"
trap 'rm -f "$body"' EXIT

status="$(printf 'Authorization: Bearer %s\n' "$VERCEL_TOKEN" \
  | curl -sS --max-time 20 -o "$body" -w '%{http_code}' -H @- \
      https://api.vercel.com/v5/user/tokens/current)" || status="000"

case "$status" in
  2??)
    info="$(node -e '
      const t = (JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).token) || {};
      if (typeof t.expiresAt === "number") {
        const days = Math.floor((t.expiresAt - Date.now()) / 86400000);
        process.stdout.write(days + " " + new Date(t.expiresAt).toISOString().slice(0, 10));
      }' "$body" 2>/dev/null)" || info=""
    if [ -z "$info" ]; then
      echo "VERCEL_TOKEN valid (HTTP $status); tanggal kedaluwarsa tidak tersedia."
      exit 0
    fi
    days="${info%% *}"
    expires="${info#* }"
    echo "VERCEL_TOKEN valid (HTTP $status); kedaluwarsa $expires (sisa $days hari)."
    if [ "$days" -le "$warn_days" ]; then
      echo "::warning::VERCEL_TOKEN kedaluwarsa $expires (sisa $days hari). Rotasi token sebelum tanggal tersebut (lihat $doc)."
    fi
    exit 0
    ;;
  403)
    if grep -Eq '"invalidToken"[[:space:]]*:[[:space:]]*true' "$body"; then
      echo "::error::VERCEL_TOKEN tidak valid atau kedaluwarsa (HTTP 403). Buat token baru di Vercel lalu perbarui GitHub Secret VERCEL_TOKEN (lihat $doc)."
      exit 1
    fi
    echo "::warning::VERCEL_TOKEN tidak punya izin membaca metadata token (HTTP 403); validasi dilewati, perintah vercel berikutnya yang menentukan."
    exit 0
    ;;
  401|410)
    echo "::error::VERCEL_TOKEN tidak valid atau kedaluwarsa (HTTP $status). Buat token baru di Vercel lalu perbarui GitHub Secret VERCEL_TOKEN (lihat $doc)."
    exit 1
    ;;
  000)
    echo "::warning::Vercel API tidak dapat dihubungi (jaringan/timeout); validasi VERCEL_TOKEN dilewati, perintah vercel berikutnya yang menentukan."
    exit 0
    ;;
  *)
    # Mis. HTTP 404: endpoint metadata tidak tersedia untuk token ini walau token valid.
    echo "::warning::Metadata VERCEL_TOKEN tidak tersedia (HTTP $status); validasi dilewati, perintah vercel berikutnya yang menentukan."
    exit 0
    ;;
esac

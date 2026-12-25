#!/usr/bin/env sh
# Daily backup of PostgreSQL, MongoDB and uploaded document storage (RPO <= 24h when run from cron).
# Usage: scripts/backup.sh   (run from repo root, compose stack running)
set -eu
export MSYS_NO_PATHCONV=1  # Git Bash on Windows would rewrite /app inside the container
cd "$(dirname "$0")/.."
[ -f .env ] && set -a && . ./.env && set +a
BACKUP_DIR="${BACKUP_DIR:-./backups}"
RETENTION="${BACKUP_RETENTION_DAYS:-14}"
TS="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="$BACKUP_DIR/$TS"
mkdir -p "$OUT"

echo "[backup] postgres -> $OUT/postgres.dump"
docker compose exec -T postgres pg_dump -U "${POSTGRES_USER:-venturebridge}" -d "${POSTGRES_DB:-venturebridge}" -Fc > "$OUT/postgres.dump"

echo "[backup] mongo -> $OUT/mongo.archive.gz"
docker compose exec -T mongo mongodump --quiet --archive --gzip \
  -u "${MONGO_USER:-venturebridge}" -p "${MONGO_PASSWORD}" --authenticationDatabase admin > "$OUT/mongo.archive.gz"

echo "[backup] storage -> $OUT/storage.tar.gz"
docker compose exec -T backend tar -C /app -czf - storage > "$OUT/storage.tar.gz"

( cd "$OUT" && sha256sum * > SHA256SUMS )
find "$BACKUP_DIR" -mindepth 1 -maxdepth 1 -type d -mtime +"$RETENTION" -exec rm -rf {} +
echo "[backup] done: $OUT"

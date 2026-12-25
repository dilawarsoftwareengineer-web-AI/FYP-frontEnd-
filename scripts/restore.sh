#!/usr/bin/env sh
# Restore a backup produced by scripts/backup.sh. DESTRUCTIVE: replaces current DB/storage contents.
# Usage: scripts/restore.sh backups/<timestamp> [--yes]
set -eu
export MSYS_NO_PATHCONV=1  # Git Bash on Windows would rewrite /app inside the container
cd "$(dirname "$0")/.."
[ -f .env ] && set -a && . ./.env && set +a
SRC="${1:?usage: restore.sh <backup-dir> [--yes]}"
[ -d "$SRC" ] || { echo "no such backup: $SRC" >&2; exit 1; }
( cd "$SRC" && sha256sum -c SHA256SUMS )
if [ "${2:-}" != "--yes" ]; then
  printf "This overwrites the live databases and storage. Type 'restore' to continue: "
  read -r ans; [ "$ans" = "restore" ] || { echo aborted; exit 1; }
fi

echo "[restore] postgres"
docker compose exec -T postgres pg_restore --clean --if-exists --no-owner \
  -U "${POSTGRES_USER:-venturebridge}" -d "${POSTGRES_DB:-venturebridge}" < "$SRC/postgres.dump"

echo "[restore] mongo"
docker compose exec -T mongo mongorestore --quiet --drop --archive --gzip \
  -u "${MONGO_USER:-venturebridge}" -p "${MONGO_PASSWORD}" --authenticationDatabase admin < "$SRC/mongo.archive.gz"

echo "[restore] storage"
docker compose exec -T backend sh -c 'rm -rf /app/storage/* && tar -C /app -xzf -' < "$SRC/storage.tar.gz"
echo "[restore] done"

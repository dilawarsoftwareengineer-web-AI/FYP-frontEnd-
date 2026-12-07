#!/usr/bin/env sh
# Backup + restore drill (NFR-R2, SEC-13): pg_dump/mongodump, restore into scratch targets,
# compare per-table row counts and alembic revision. Exit 0 only if everything matches.
#
# Runs the client tools inside the database containers (no local pg_dump needed):
#   PG_CONTAINER=vb-postgres PG_USER=vb PG_DB=vb_drill MONGO_CONTAINER=vb-mongo MONGO_DB=venturebridge \
#   BACKUP_DIR=./backups sh scripts/backup_restore_drill.sh
# The PostgreSQL password is read by the container from its own environment; nothing secret is passed here.
set -eu

PG_CONTAINER="${PG_CONTAINER:?set PG_CONTAINER}"
PG_USER="${PG_USER:?set PG_USER}"
PG_DB="${PG_DB:?set PG_DB}"
MONGO_CONTAINER="${MONGO_CONTAINER:-}"
MONGO_DB="${MONGO_DB:-venturebridge}"
BACKUP_DIR="${BACKUP_DIR:-./backups}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
RESTORE_DB="${PG_DB}_restore_drill"
mkdir -p "$BACKUP_DIR"

psql_c() { docker exec "$PG_CONTAINER" psql -U "$PG_USER" -d "$1" -At -c "$2"; }

counts() {  # "table count" lines for every public table, sorted
  for t in $(psql_c "$1" "select tablename from pg_tables where schemaname='public' order by 1"); do
    echo "$t $(psql_c "$1" "select count(*) from \"$t\"")"
  done
}

echo "[1/5] pg_dump $PG_DB"
PG_FILE="$BACKUP_DIR/pg_${PG_DB}_${STAMP}.dump"
docker exec "$PG_CONTAINER" pg_dump -U "$PG_USER" -Fc "$PG_DB" > "$PG_FILE"
test -s "$PG_FILE"
echo "      $(wc -c < "$PG_FILE") bytes -> $PG_FILE"

echo "[2/5] restore into $RESTORE_DB"
psql_c postgres "DROP DATABASE IF EXISTS \"$RESTORE_DB\" WITH (FORCE)" >/dev/null
psql_c postgres "CREATE DATABASE \"$RESTORE_DB\"" >/dev/null
docker exec -i "$PG_CONTAINER" pg_restore -U "$PG_USER" -d "$RESTORE_DB" --no-owner --exit-on-error < "$PG_FILE"

echo "[3/5] compare row counts"
SRC="$(counts "$PG_DB")"; DST="$(counts "$RESTORE_DB")"
echo "$SRC" | sed 's/^/      /'
if [ "$SRC" != "$DST" ]; then echo "FAIL: row counts differ"; echo "$DST"; exit 1; fi
SRC_REV="$(psql_c "$PG_DB" "select version_num from alembic_version" 2>/dev/null || true)"
DST_REV="$(psql_c "$RESTORE_DB" "select version_num from alembic_version" 2>/dev/null || true)"
[ "$SRC_REV" = "$DST_REV" ] || { echo "FAIL: alembic revision differs"; exit 1; }
echo "      tables=$(echo "$SRC" | grep -c .) alembic=$SRC_REV OK"
psql_c postgres "DROP DATABASE \"$RESTORE_DB\" WITH (FORCE)" >/dev/null

if [ -n "$MONGO_CONTAINER" ]; then
  echo "[4/5] mongodump $MONGO_DB"
  M_FILE="$BACKUP_DIR/mongo_${MONGO_DB}_${STAMP}.archive.gz"
  docker exec "$MONGO_CONTAINER" mongodump --quiet --db "$MONGO_DB" --archive --gzip > "$M_FILE"
  test -s "$M_FILE"
  echo "[5/5] mongorestore into ${MONGO_DB}_restore_drill and compare"
  docker exec -i "$MONGO_CONTAINER" mongorestore --quiet --drop --archive --gzip \
    --nsFrom "${MONGO_DB}.*" --nsTo "${MONGO_DB}_restore_drill.*" < "$M_FILE"
  JS='const s=db.getSiblingDB(SRC),d=db.getSiblingDB(SRC+"_restore_drill");let ok=true;
      s.getCollectionNames().sort().forEach(c=>{const a=s[c].countDocuments(),b=d[c].countDocuments();print(c,a,b);if(a!==b)ok=false});
      d.dropDatabase(); if(!ok) quit(1);'
  docker exec "$MONGO_CONTAINER" mongosh --quiet --eval "const SRC='$MONGO_DB'; $JS" | sed 's/^/      /'
else
  echo "[4/5][5/5] MONGO_CONTAINER not set: MongoDB drill skipped"
fi
echo "DRILL PASSED $STAMP"

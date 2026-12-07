#!/usr/bin/env sh
# Run the SYNTHETIC demo seed + real verification pipeline inside the backend image (has Tesseract).
# Usage (from backend/):  DEMO_ADMIN_PASSWORD=... DEMO_BUSINESS_PASSWORD=... DEMO_INVESTOR_PASSWORD=... sh scripts/demo_pipeline_docker.sh [data_dir]
# Result: <data_dir>/demo.db (SQLite) + <data_dir>/storage (encrypted documents). Point the API at them with
#   DATABASE_URL=sqlite:///<data_dir>/demo.db STORAGE_DIR=<data_dir>/storage
# Passwords are passed through from your environment; nothing is stored in this file.
set -eu
DATA_DIR="${1:-$(pwd)/demo_data}"
mkdir -p "$DATA_DIR"
: "${DEMO_ADMIN_PASSWORD:?set it}" "${DEMO_BUSINESS_PASSWORD:?set it}" "${DEMO_INVESTOR_PASSWORD:?set it}"
docker image inspect vb-demo-backend:local >/dev/null 2>&1 || docker build -t vb-demo-backend:local .
MSYS_NO_PATHCONV=1 docker run --rm --name vb-demo-seed --user root \
  -v "$DATA_DIR:/data" -v "$(pwd)/scripts:/app/scripts:ro" \
  -e DATABASE_URL=sqlite:////data/demo.db -e STORAGE_DIR=/data/storage -e ENVIRONMENT=development \
  ${SECRET_KEY:+-e SECRET_KEY} ${STORAGE_ENCRYPTION_KEY:+-e STORAGE_ENCRYPTION_KEY} ${MESSAGE_ENCRYPTION_KEY:+-e MESSAGE_ENCRYPTION_KEY} -e DEMO_ADMIN_PASSWORD -e DEMO_BUSINESS_PASSWORD -e DEMO_INVESTOR_PASSWORD \
  vb-demo-backend:local sh -c 'alembic upgrade head && python -m scripts.seed_demo --pipeline'

#!/usr/bin/env sh
# Seed demo data into the running backend container. Delegates to the backend-owned seed script
# (backend/scripts/seed_demo.py); fails clearly if that script does not exist yet.
# Usage: DEMO_ADMIN_PASSWORD=... DEMO_BUSINESS_PASSWORD=... DEMO_INVESTOR_PASSWORD=... scripts/init-demo.sh [--pipeline]
set -eu
cd "$(dirname "$0")/.."
docker compose exec -T backend alembic upgrade head
if docker compose exec -T backend test -f scripts/seed_demo.py; then
  docker compose exec -T -e DEMO_ADMIN_PASSWORD -e DEMO_BUSINESS_PASSWORD -e DEMO_INVESTOR_PASSWORD backend python -m scripts.seed_demo "$@"
else
  echo "backend/scripts/seed_demo.py not found - demo seeding is not available" >&2
  exit 1
fi

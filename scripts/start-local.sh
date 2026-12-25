#!/usr/bin/env sh
# Reproducible local startup: creates .env (random secrets) and a self-signed dev cert if missing,
# then builds and starts the full stack. Usage: scripts/start-local.sh
set -eu
cd "$(dirname "$0")/.."

if [ ! -f .env ]; then
  echo "[start] creating .env from .env.example with random secrets"
  rnd() { openssl rand -hex "$1"; }
  key() { openssl rand -base64 32; }
  sed -e "s/^SECRET_KEY=.*/SECRET_KEY=$(rnd 32)/" \
      -e "s|^MESSAGE_ENCRYPTION_KEY=.*|MESSAGE_ENCRYPTION_KEY=$(key)|" \
      -e "s|^STORAGE_ENCRYPTION_KEY=.*|STORAGE_ENCRYPTION_KEY=$(key)|" \
      -e "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$(rnd 16)/" \
      -e "s/^MONGO_PASSWORD=.*/MONGO_PASSWORD=$(rnd 16)/" .env.example > .env
fi

if [ ! -f nginx/certs/fullchain.pem ]; then
  echo "[start] generating self-signed TLS cert for localhost (dev only)"
  openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
    -keyout nginx/certs/privkey.pem -out nginx/certs/fullchain.pem \
    -subj "/CN=localhost" -addext "subjectAltName=DNS:localhost,IP:127.0.0.1"
fi

docker compose config -q
docker compose up -d --build
docker compose ps
echo "[start] open https://localhost (self-signed cert warning expected)"

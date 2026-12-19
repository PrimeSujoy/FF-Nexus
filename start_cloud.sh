#!/usr/bin/env sh
set -e

PORT_TO_USE="${PORT:-8501}"
ADDR_TO_USE="${HOST_BIND_ADDRESS:-0.0.0.0}"

exec python -m streamlit run app.py \
  --server.port="${PORT_TO_USE}" \
  --server.address="${ADDR_TO_USE}" \
  --server.headless=true \
  --server.enableCORS=false \
  --server.enableXsrfProtection=false \
  --server.enableWebsocketCompression=false

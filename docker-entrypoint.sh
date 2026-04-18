#!/bin/sh
set -eu

VECTORAI_HOST="${VECTORAI_HOST:-127.0.0.1}"
VECTORAI_PORT="${VECTORAI_PORT:-50051}"
VECTORAI_ENGINE_PATH="${VECTORAI_ENGINE_PATH:-/data}"
APP_HOST="${APP_HOST:-0.0.0.0}"
APP_PORT="${APP_PORT:-8000}"
APP_LOG_LEVEL="${APP_LOG_LEVEL:-warning}"

if [ "$VECTORAI_HOST" = "vectorai" ]; then
  VECTORAI_HOST="127.0.0.1"
  export VECTORAI_HOST
fi

mkdir -p "$VECTORAI_ENGINE_PATH"

/usr/local/actianvectorai/bin/actian-vectorai-grpc-server \
  --port "$VECTORAI_PORT" \
  --engine-path "$VECTORAI_ENGINE_PATH" &
VECTORAI_PID=$!

cleanup() {
  kill "$VECTORAI_PID" 2>/dev/null || true
}

trap cleanup INT TERM EXIT

python - <<'PY'
import os
import socket
import sys
import time

host = os.environ.get("VECTORAI_HOST", "127.0.0.1")
port = int(os.environ.get("VECTORAI_PORT", "50051"))
deadline = time.time() + 45

while time.time() < deadline:
    try:
        with socket.create_connection((host, port), timeout=1):
            sys.exit(0)
    except OSError:
        time.sleep(1)

print(f"VectorAI did not become ready on {host}:{port} within 45 seconds", file=sys.stderr)
sys.exit(1)
PY

cd /app/actian-exchange
exec uvicorn main:app --host "$APP_HOST" --port "$APP_PORT" --log-level "$APP_LOG_LEVEL"

#!/usr/bin/env bash
set -euo pipefail

# -------------------------------------------------------------------
# webhook_demo.sh
# - Reuses an already-running webhook server if /health is OK
# - Otherwise starts one (nohup) and waits until /health is OK
# - POSTs a demo event, fetches a block, validates it, prints results
#
# Usage:
#   bash proto/tools/webhook_demo.sh
#
# Optional env:
#   WEBHOOK_HOST=127.0.0.1
#   WEBHOOK_PORT=8787
#   WEBHOOK_URL=http://127.0.0.1:8787
# -------------------------------------------------------------------

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export PYTHONPATH="${REPO_ROOT}${PYTHONPATH:+:${PYTHONPATH}}"

HOST="${WEBHOOK_HOST:-127.0.0.1}"
PORT="${WEBHOOK_PORT:-8787}"
BASE_URL="${WEBHOOK_URL:-http://${HOST}:${PORT}}"

OUT_BLOCK="${OUT_BLOCK_PATH:-/tmp/webhook_block.json}"
LOG_PATH="${LOG_PATH:-/tmp/webhook_server.log}"
PID_PATH="${PID_PATH:-/tmp/webhook_server.pid}"

PAYLOAD='{"event":"deploy","service":"web","version":"1.2.3"}'

has_cmd() { command -v "$1" >/dev/null 2>&1; }

say() { printf '%s\n' "$*"; }

health_ok() {
  curl -fsS "${BASE_URL}/health" >/dev/null 2>&1
}

start_server() {
  # Start server in background
  nohup python -m proto.core.adapters.webhook.server --host "${HOST}" --port "${PORT}" \
    >"${LOG_PATH}" 2>&1 &
  echo $! >"${PID_PATH}"
}

wait_for_health() {
  # Wait up to ~4s
  for _ in {1..20}; do
    if health_ok; then
      return 0
    fi
    sleep 0.2
  done
  return 1
}

say "Using webhook server at ${BASE_URL}"

if health_ok; then
  say "Health OK (server already running)"
else
  say "No server detected; starting..."
  start_server

  if wait_for_health; then
    say "Health OK (server started)"
  else
    say "ERROR: server did not become healthy. See logs: ${LOG_PATH}"
    tail -n 80 "${LOG_PATH}" || true
    exit 1
  fi
fi

say "POST /event payload: ${PAYLOAD}"
if has_cmd jq; then
  curl -fsS -X POST "${BASE_URL}/event" \
    -H 'Content-Type: application/json' \
    -d "${PAYLOAD}" | jq
else
  curl -fsS -X POST "${BASE_URL}/event" \
    -H 'Content-Type: application/json' \
    -d "${PAYLOAD}"
  echo
fi

# Fetch a block and save it
# If jq exists, quickly sanity-check that it has a header field.
say "GET /block -> ${OUT_BLOCK}"
if has_cmd jq; then
  curl -fsS "${BASE_URL}/block" | tee "${OUT_BLOCK}" | jq '.header' >/dev/null
else
  curl -fsS "${BASE_URL}/block" | tee "${OUT_BLOCK}" >/dev/null
fi
say "Saved block to ${OUT_BLOCK}"

# Validate
say "Validate block:"
python -m proto.core.validator.validate "${OUT_BLOCK}" | tee /tmp/webhook_validate_out.json >/dev/null

if has_cmd jq; then
  VERDICT="$(jq -r '.verdict // empty' /tmp/webhook_validate_out.json 2>/dev/null || true)"
else
  # fallback: crude grep
  VERDICT="$(grep -o '"verdict"[[:space:]]*:[[:space:]]*"[^"]*"' /tmp/webhook_validate_out.json | head -n1 | sed -E 's/.*"verdict"[[:space:]]*:[[:space:]]*"([^"]*)".*/\1/' || true)"
fi

if [[ "${VERDICT}" == "ACCEPT" ]]; then
  say "WEBHOOK_DEMO_OK"
  exit 0
fi

say "WEBHOOK_DEMO_FAILED (verdict=${VERDICT:-UNKNOWN})"
exit 1
#!/usr/bin/env bash
# Smoke test da Sophia: healthcheck + página inicial respondendo.
# Uso: smoke-test.sh <base-url> [tentativas]
# Ex.: smoke-test.sh http://127.0.0.1:8201
# Não usa segredo nenhum e não altera estado.
set -euo pipefail

base_url="${1:?uso: smoke-test.sh <base-url> [tentativas]}"
attempts="${2:-30}"
base_url="${base_url%/}"

for attempt in $(seq 1 "$attempts"); do
  if curl -fsS --max-time 5 "${base_url}/healthz" >/dev/null 2>&1; then
    echo "healthz OK em ${base_url} (tentativa ${attempt}/${attempts})"
    break
  fi
  if [ "$attempt" -eq "$attempts" ]; then
    echo "::error::healthz não respondeu em ${base_url} após ${attempts} tentativas" >&2
    exit 1
  fi
  sleep 2
done

status="$(curl -sS -o /dev/null -w '%{http_code}' --max-time 10 "${base_url}/" || echo 000)"
case "$status" in
  2*|3*)
    echo "smoke OK: GET / -> HTTP ${status}"
    ;;
  *)
    echo "::error::smoke falhou: GET / -> HTTP ${status} em ${base_url}" >&2
    exit 1
    ;;
esac

#!/usr/bin/env bash
# Sophia — Assistente MabGeek: atualização automática na VM (CD).
#
# Faz git pull da branch de deploy, reinstala o pacote e reinicia os
# serviços systemd do bot e do painel. Pensado para rodar pelo timer
# deploy/sophia-update.timer (verificação periódica) ou manualmente:
#
#   ~/sophia-assistente-mabgeek/deploy/update.sh [--force]
#
# Sem commit novo na branch, não faz nada (a menos que --force).
# Se a instalação ou os testes falharem, volta para o commit anterior
# e sai com erro, sem reiniciar os serviços.
#
# Configuração por ambiente (nenhum segredo aqui):
#   SOPHIA_HOME            pasta do repositório (padrão: pai deste script)
#   SOPHIA_BRANCH          branch de deploy (padrão: develop)
#   SOPHIA_PIP_EXTRAS      extras do pip (padrão: bot)
#   SOPHIA_UPDATE_TESTS    1 = rodar pytest antes de reiniciar (padrão: 0)
#   SOPHIA_PANEL_HEALTH_URL  URL de saúde do painel
#                          (padrão: http://127.0.0.1:8000/healthz)
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOPHIA_HOME="${SOPHIA_HOME:-$(dirname "$SCRIPT_DIR")}"
SOPHIA_BRANCH="${SOPHIA_BRANCH:-develop}"
SOPHIA_PIP_EXTRAS="${SOPHIA_PIP_EXTRAS:-bot}"
SOPHIA_UPDATE_TESTS="${SOPHIA_UPDATE_TESTS:-0}"
SOPHIA_PANEL_HEALTH_URL="${SOPHIA_PANEL_HEALTH_URL:-http://127.0.0.1:8000/healthz}"
FORCE=0
[ "${1:-}" = "--force" ] && FORCE=1

log() { printf '[sophia-update %s] %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*"; }

cd "$SOPHIA_HOME"

# Uma atualização por vez.
exec 9>"/tmp/sophia-update.lock"
if ! flock -n 9; then
  log "outra atualização já está rodando; saindo."
  exit 0
fi

if [ ! -x .venv/bin/python ]; then
  log "ERRO: .venv não encontrado em $SOPHIA_HOME. Crie com: python3 -m venv .venv"
  exit 1
fi

PREVIOUS_SHA="$(git rev-parse HEAD)"
git fetch --quiet origin "$SOPHIA_BRANCH"
TARGET_SHA="$(git rev-parse "origin/$SOPHIA_BRANCH")"

if [ "$PREVIOUS_SHA" = "$TARGET_SHA" ] && [ "$FORCE" -ne 1 ]; then
  log "sem novidade em origin/$SOPHIA_BRANCH ($PREVIOUS_SHA); nada a fazer."
  exit 0
fi

log "atualizando $PREVIOUS_SHA -> $TARGET_SHA (branch $SOPHIA_BRANCH)"
git checkout --quiet "$SOPHIA_BRANCH"
if ! git pull --quiet --ff-only origin "$SOPHIA_BRANCH"; then
  log "ERRO: git pull não foi fast-forward; resolva manualmente na VM."
  exit 1
fi

rollback() {
  log "ERRO: $1. Voltando para $PREVIOUS_SHA."
  git reset --hard --quiet "$PREVIOUS_SHA"
  .venv/bin/pip install --quiet ".[$SOPHIA_PIP_EXTRAS]" || true
  exit 1
}

.venv/bin/pip install --quiet ".[$SOPHIA_PIP_EXTRAS]" \
  || rollback "pip install falhou"

if [ "$SOPHIA_UPDATE_TESTS" = "1" ]; then
  PYTHONPATH=src .venv/bin/python -m pytest tests -q \
    || rollback "testes falharam"
fi

restart_service() {
  local service="$1"
  if systemctl list-unit-files "$service" >/dev/null 2>&1 \
      && systemctl cat "$service" >/dev/null 2>&1; then
    log "reiniciando $service"
    sudo -n systemctl restart "$service" 2>/dev/null \
      || systemctl restart "$service"
  else
    log "serviço $service não instalado; pulando (ver docs/ci-cd.md)."
  fi
}

restart_service sophia-bot.service
restart_service sophia-panel.service

# Saúde do painel (se ele estiver instalado/rodando).
if systemctl is-active --quiet sophia-panel.service 2>/dev/null; then
  for _ in 1 2 3 4 5 6 7 8 9 10; do
    if curl --silent --fail --max-time 2 "$SOPHIA_PANEL_HEALTH_URL" >/dev/null; then
      log "painel respondeu em $SOPHIA_PANEL_HEALTH_URL"
      break
    fi
    sleep 1
  done
fi

log "atualização concluída: $(git rev-parse HEAD)"

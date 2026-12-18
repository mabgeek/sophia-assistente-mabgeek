#!/usr/bin/env bash
# Troca o tráfego de produção para a cor indicada (blue ou green).
# É também o rollback: voltar é chamar este script com a cor anterior,
# que continua no ar com a versão anterior.
#
# Uso: switch-production.sh <blue|green>
#
# Pré-requisitos (docs/pipelines.md):
# - Cor de destino já implantada e saudável (deploy-environment.sh).
# - Caddy importando o arquivo de upstream
#   (${SOPHIA_CADDY_UPSTREAM_FILE:-/etc/caddy/sophia-upstream.caddy}),
#   ver deploy/pipelines/Caddyfile.example.
# - GMUD aprovado e aprovação no GitHub Environment `production`
#   antes de ativar em produção de verdade.
#
# Ordem da troca (sem duplicar a Sophia no Discord):
#   1. valida healthcheck da cor nova (ainda sem tráfego);
#   2. para o bot da cor antiga;
#   3. aponta o Caddy para a cor nova e recarrega;
#   4. sobe o bot da cor nova e faz smoke.
# Se algo falhar depois do passo 3, restaura o upstream anterior,
# recarrega o Caddy e religa o bot antigo antes de sair com erro.
set -euo pipefail

target="${1:?uso: switch-production.sh <blue|green>}"
case "$target" in
  blue)  target_port=8201; other=green ;;
  green) target_port=8202; other=blue ;;
  *)
    echo "::error::cor inválida: ${target} (use blue ou green)" >&2
    exit 2
    ;;
esac

deploy_root="${SOPHIA_DEPLOY_ROOT:-/opt/sophia}"
upstream_file="${SOPHIA_CADDY_UPSTREAM_FILE:-/etc/caddy/sophia-upstream.caddy}"
caddyfile="${SOPHIA_CADDYFILE:-/etc/caddy/Caddyfile}"
active_file="${deploy_root}/production-active-color"
target_dir="${deploy_root}/production-${target}"
other_dir="${deploy_root}/production-${other}"

exec 9>"${deploy_root}/.production-switch.lock"
if ! flock -n 9; then
  echo "::error::já existe uma troca de produção em andamento" >&2
  exit 1
fi

if [ ! -f "${target_dir}/.deployed-version" ]; then
  echo "::error::production-${target} sem .deployed-version; implante a cor antes de trocar" >&2
  exit 1
fi

previous="desconhecida"
[ -f "$active_file" ] && previous="$(cat "$active_file")"
echo "Produção: cor ativa=${previous} -> destino=${target}"
echo "Versão do destino:"
cat "${target_dir}/.deployed-version"

# 1. Cor nova saudável antes de receber qualquer tráfego.
"${target_dir}/deploy/pipelines/smoke-test.sh" "http://127.0.0.1:${target_port}" 5

compose_for() {
  local color="$1"
  (cd "${deploy_root}/production-${color}" && \
    SOPHIA_PANEL_HOST_PORT="$([ "$color" = blue ] && echo 8201 || echo 8202)" \
    SOPHIA_MONGODB_VOLUME="${SOPHIA_MONGODB_VOLUME:-sophia-production-mongodb-data}" \
    SOPHIA_POSTGRES_VOLUME="${SOPHIA_POSTGRES_VOLUME:-sophia-production-postgres-data}" \
    docker compose -p "sophia-production-${color}" \
      -f docker-compose.yml \
      -f deploy/pipelines/docker-compose.environment.yml "${@:2}")
}

reload_caddy() {
  caddy validate --config "$caddyfile" >/dev/null
  if command -v systemctl >/dev/null 2>&1; then
    systemctl reload caddy
  else
    caddy reload --config "$caddyfile"
  fi
}

backup_upstream=""
if [ -f "$upstream_file" ]; then
  backup_upstream="$(mktemp)"
  cp "$upstream_file" "$backup_upstream"
fi

rollback_switch() {
  echo "::error::troca falhou; restaurando a cor anterior (${other})" >&2
  if [ -n "$backup_upstream" ]; then
    cp "$backup_upstream" "$upstream_file"
    reload_caddy || true
  fi
  compose_for "$target" stop bot >/dev/null 2>&1 || true
  compose_for "$other" up -d bot >/dev/null 2>&1 || true
}

# 2. Para o bot antigo (nunca dois bots com o mesmo token).
compose_for "$other" stop bot >/dev/null 2>&1 || true

# 3. Aponta o Caddy para a cor nova (escrita atômica + reload).
tmp_upstream="$(mktemp "$(dirname "$upstream_file")/.sophia-upstream.XXXXXX")"
printf 'reverse_proxy 127.0.0.1:%s\n' "$target_port" > "$tmp_upstream"
mv "$tmp_upstream" "$upstream_file"
if ! reload_caddy; then
  rollback_switch
  exit 1
fi

# 4. Sobe o bot da cor nova e confirma saúde.
if ! compose_for "$target" up -d bot; then
  rollback_switch
  exit 1
fi
if ! "${target_dir}/deploy/pipelines/smoke-test.sh" "http://127.0.0.1:${target_port}" 10; then
  rollback_switch
  exit 1
fi
if [ -n "${SOPHIA_PUBLIC_URL:-}" ]; then
  if ! "${target_dir}/deploy/pipelines/smoke-test.sh" "$SOPHIA_PUBLIC_URL" 10; then
    rollback_switch
    exit 1
  fi
fi

printf '%s\n' "$target" > "$active_file"
{
  echo "active_color=${target}"
  echo "previous_color=${previous}"
  echo "switched_at_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
} >> "${deploy_root}/production-switch.log"

echo "Produção agora na cor ${target} (anterior: ${previous}, mantida para rollback)."

#!/usr/bin/env bash
# Deploy da Sophia num ambiente da esteira (roda NO servidor, via SSM).
#
# Uso: deploy-environment.sh <ambiente> <git-sha>
#   ambiente: frontend-development | frontend-test | frontend-homologation
#             backend-development  | backend-test  | backend-homologation
#             production-blue | production-green
#             (legado, só manual: development | homologation)
#
# Pipelines separadas front-end (Rebeca) x back-end (Dohko) para
# dev/tst/hml, decisão do Sr. Cléo em 2026-12-16; produção blue/green
# segue geral (aplicação inteira), com o Paulo. O ambiente tst fica
# preparado, mas a promoção atual é dev -> hml direto (sem QAs ainda).
# Front-end: aplicação Node.js + TypeScript (frontend/Dockerfile),
# sem bot e sem banco; proxy /api e /auth para o back-end Python do
# mesmo estágio. DEV = 2 aplicações (Dohko, 2026-12-16).
# Back-end: sobe a stack do painel (Compose), como antes.
#
# Contrato do servidor (docs/pipelines.md):
#   /opt/sophia/<ambiente>/   clone do repositório + .env (chmod 600)
# O workflow já fez `git fetch` + `git checkout --detach <sha>` nesta
# pasta antes de chamar este script, então o script executado é o da
# versão que está sendo implantada.
#
# Segurança:
# - Não lê nem imprime segredo: o .env é consumido só pelo Compose.
# - Em produção (blue/green) sobe SÓ o painel da cor nova, sem
#   tráfego e com o bot parado: quem liga o bot e troca o tráfego é
#   switch-production.sh, depois da aprovação. Isso evita duas
#   Sophias respondendo no Discord ao mesmo tempo.
# - Desenvolvimento/homologação também sobem só o painel por padrão;
#   o bot só entra com SOPHIA_START_BOT=1 e token próprio do ambiente
#   (nunca o token de produção).
set -euo pipefail

environment="${1:?uso: deploy-environment.sh <ambiente> <git-sha>}"
git_sha="${2:?uso: deploy-environment.sh <ambiente> <git-sha>}"
deploy_root="${SOPHIA_DEPLOY_ROOT:-/opt/sophia}"
app_dir="${deploy_root}/${environment}"

case "$environment" in
  backend-development)   default_port=8101 ;;
  backend-homologation)  default_port=8102 ;;
  backend-test)          default_port=8103 ;;
  frontend-development)  default_port=8114 ;;
  frontend-homologation) default_port=8112 ;;
  frontend-test)         default_port=8113 ;;
  development)           default_port=8101 ;;
  homologation)          default_port=8102 ;;
  production-blue)       default_port=8201 ;;
  production-green)      default_port=8202 ;;
  *)
    echo "::error::ambiente inválido: ${environment}" >&2
    exit 2
    ;;
esac

if ! printf '%s' "$git_sha" | grep -Eq '^[0-9a-f]{7,40}$'; then
  echo "::error::git-sha inválido: ${git_sha}" >&2
  exit 2
fi

if [ ! -d "$app_dir/.git" ]; then
  echo "::error::clone não encontrado em ${app_dir} (bootstrap pendente, ver docs/pipelines.md)" >&2
  exit 1
fi
case "$environment" in
  frontend-*) ;;  # estático: sem segredo, sem .env
  *)
    if [ ! -f "$app_dir/.env" ]; then
      echo "::error::.env não encontrado em ${app_dir} (segredos só no servidor, ver docs/pipelines.md)" >&2
      exit 1
    fi
    ;;
esac

# Uma implantação por ambiente de cada vez.
exec 9>"${deploy_root}/.deploy-${environment}.lock"
if ! flock -n 9; then
  echo "::error::já existe um deploy em andamento para ${environment}" >&2
  exit 1
fi

cd "$app_dir"

current_sha="$(git rev-parse HEAD)"
if [ "$current_sha" != "$git_sha" ] && [ "${current_sha#"$git_sha"}" = "$current_sha" ]; then
  echo "::error::checkout em ${current_sha}, esperado ${git_sha}; abortando" >&2
  exit 1
fi

export SOPHIA_PANEL_HOST_PORT="${SOPHIA_PANEL_HOST_PORT:-$default_port}"
# Bancos: produção blue/green compartilham os mesmos volumes;
# desenvolvimento e homologação são isolados.
case "$environment" in
  production-*)
    export SOPHIA_MONGODB_VOLUME="${SOPHIA_MONGODB_VOLUME:-sophia-production-mongodb-data}"
    export SOPHIA_POSTGRES_VOLUME="${SOPHIA_POSTGRES_VOLUME:-sophia-production-postgres-data}"
    ;;
  *)
    export SOPHIA_MONGODB_VOLUME="${SOPHIA_MONGODB_VOLUME:-sophia-${environment}-mongodb-data}"
    export SOPHIA_POSTGRES_VOLUME="${SOPHIA_POSTGRES_VOLUME:-sophia-${environment}-postgres-data}"
    ;;
esac

if [ "${environment#frontend-}" != "$environment" ]; then
  # Front-end separado: aplicação Node.js + TypeScript. Sem bot e
  # sem banco; proxy same-origin de /api e /auth para o back-end
  # Python do mesmo estágio (docs/2-aplicacoes-dev.md).
  if [ ! -f "$app_dir/frontend/Dockerfile" ]; then
    echo "::error::frontend/Dockerfile não encontrado em ${app_dir}" >&2
    exit 1
  fi
  case "$environment" in
    frontend-development)   backend_port=8101 ;;
    frontend-homologation)  backend_port=8102 ;;
    frontend-test)          backend_port=8103 ;;
  esac
  export SOPHIA_BACKEND_URL="${SOPHIA_BACKEND_URL:-http://127.0.0.1:${backend_port}}"
  echo "Deploy ${environment} @ ${git_sha} (aplicação Node+TS, porta local ${SOPHIA_PANEL_HOST_PORT}, backend ${SOPHIA_BACKEND_URL})"
  docker compose -p "sophia-${environment}" \
    -f deploy/pipelines/docker-compose.frontend.yml up -d --build frontend
  deploy/pipelines/smoke-test.sh "http://127.0.0.1:${SOPHIA_PANEL_HOST_PORT}"
  {
    echo "environment=${environment}"
    echo "git_sha=${git_sha}"
    echo "panel_host_port=${SOPHIA_PANEL_HOST_PORT}"
    echo "deployed_at_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  } > .deployed-version
  chmod 644 .deployed-version
  echo "Deploy concluído: ${environment} @ ${git_sha}"
  cat .deployed-version
  exit 0
fi

compose=(docker compose -p "sophia-${environment}"
  -f docker-compose.yml
  -f deploy/pipelines/docker-compose.environment.yml)

echo "Deploy ${environment} @ ${git_sha} (porta local ${SOPHIA_PANEL_HOST_PORT})"
"${compose[@]}" up -d --build panel

case "$environment" in
  production-*)
    # Cor inativa nunca roda o bot: só a cor ativa responde no Discord.
    "${compose[@]}" stop bot >/dev/null 2>&1 || true
    ;;
  *)
    if [ "${SOPHIA_START_BOT:-0}" = "1" ]; then
      "${compose[@]}" up -d bot
    else
      "${compose[@]}" stop bot >/dev/null 2>&1 || true
      echo "Bot não iniciado em ${environment} (SOPHIA_START_BOT!=1; token próprio é pré-requisito)."
    fi
    ;;
esac

deploy/pipelines/smoke-test.sh "http://127.0.0.1:${SOPHIA_PANEL_HOST_PORT}"

# Registro da versão implantada (sem segredo), para auditoria/rollback.
{
  echo "environment=${environment}"
  echo "git_sha=${git_sha}"
  echo "panel_host_port=${SOPHIA_PANEL_HOST_PORT}"
  echo "deployed_at_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
} > .deployed-version
chmod 644 .deployed-version

echo "Deploy concluído: ${environment} @ ${git_sha}"
cat .deployed-version

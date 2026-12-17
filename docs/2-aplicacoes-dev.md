# DEV: 2 aplicações — front-end Node+TS e back-end Python

Decisão do Dohko (Tech Leader) em 2026-12-16: **em DEV são 2 aplicações
separadas**, cada uma com build, imagem, pipeline e porta próprias.

| Aplicação | Stack | Código | Imagem | Porta DEV | Pipeline |
|---|---|---|---|---|---|
| Front-end | Node.js 20 + TypeScript | `frontend/` (`src/server.ts` + telas) | `frontend/Dockerfile` | 8082 (público) / 8114 (local) | `deploy-frontend-development.yml` |
| Back-end | Python 3.12 (painel/API + bot) | `src/` | `Dockerfile` (raiz) | 8101 (local) | `deploy-backend-development.yml` |

## Como funciona

- O front-end é uma **aplicação Node** (`frontend/src/server.ts`, sem
  dependência de runtime): serve `index.html`, `styles.css`, `assets/` e
  `dist/app/`; asset inexistente é **404** (nunca HTML disfarçado).
- `/api/` e `/auth/` vão por **proxy same-origin** para o back-end Python
  (`SOPHIA_BACKEND_URL`), preservando cookie de sessão e CSRF. Login segue
  só `identify guilds`, nunca `bot`.
- `/healthz` do front responde `{"ok":true,"app":"sophia-frontend",...}`;
  o `/healthz` do back-end continua no Python.
- Bancos (MongoDB/PostgreSQL) são do back-end; o front não tem banco,
  bot nem segredo.

## Rodar local (DEV)

```bash
docker compose -f docker-compose.dev.yml up -d --build
# front: http://localhost:8082   back: http://localhost:8101/healthz
```

Sem Docker: `cd frontend && npm ci && npm run build && npm start`
(`PORT` e `SOPHIA_BACKEND_URL` por variável de ambiente).

## Deploy DEV (AWS)

`deploy/pipelines/deploy-environment.sh frontend-development <sha>` sobe
só a aplicação Node (Compose `deploy/pipelines/docker-compose.frontend.yml`,
porta local 8114, proxy para o back-end em 8101) e roda o smoke test;
`backend-development` sobe só o Python (8101). Publicação no gateway
:8082 e variáveis/OIDC dos Environments seguem com o Paulo
(`docs/pipelines.md`, `docs/ambientes-urls.md`); nada aqui ativa produção.

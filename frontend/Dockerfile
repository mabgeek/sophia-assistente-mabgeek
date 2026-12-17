# Aplicação front-end da Sophia: Node.js + TypeScript (build e runtime).
# Decisão do Dohko (2026-12-16): DEV com 2 aplicações — este front-end
# Node/TS e o back-end Python (Dockerfile da raiz). Ver docs/2-aplicacoes-dev.md.
FROM node:20-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY tsconfig.json tsconfig.app.json tsconfig.server.json ./
COPY src ./src
RUN npm run build

FROM node:20-alpine
ENV NODE_ENV=production PORT=8080
WORKDIR /app
COPY --from=build /app/dist ./dist
COPY index.html styles.css ./
COPY assets ./assets
USER node
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD wget -qO- http://127.0.0.1:${PORT:-8080}/healthz || exit 1
CMD ["node", "dist/server/server.js"]

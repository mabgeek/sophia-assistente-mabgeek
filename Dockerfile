# Sophia — Assistente MabGeek (bot + painel na mesma imagem).
# Guia completo: docs/docker.md
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Dependências primeiro (cache de camada): só o necessário p/ instalar.
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --upgrade pip \
    && pip install ".[bot,mongo,postgres]"

# Usuário não-root.
RUN useradd --create-home --uid 10001 sophia \
    && mkdir -p /app/data \
    && chown -R sophia:sophia /app
USER sophia

EXPOSE 8000

# Saúde do painel (o serviço bot sobrescreve o healthcheck no Compose,
# pois não escuta porta HTTP).
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=4).status==200 else 1)"

# Padrão: painel. O serviço bot usa command: ["bot"] no Compose.
ENTRYPOINT ["python", "-m", "mabgeek_discord"]
CMD ["panel", "--host", "0.0.0.0", "--port", "8000"]

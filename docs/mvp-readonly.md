# MVP somente leitura — Discord → arquivo organizado (Dropbox)

Fluxo aprovado pelo Sr. Cléo: listar servidores/canais → ler mensagens →
baixar anexos → organizar em pastas prontas para o Dropbox, com índice.

## Como rodar

```powershell
$env:PYTHONPATH = "src"
$env:DISCORD_BOT_TOKEN = "<token do bot>"   # só no ambiente, nunca em arquivo

# 1) Conferir servidores e canais
python -m mabgeek_discord guilds
python -m mabgeek_discord channels <guild_id>

# 2) Sincronizar tudo para uma pasta (ex.: pasta sincronizada do Dropbox)
python -m mabgeek_discord sync --dest "C:\Users\<voce>\Dropbox\Sophia"

# Ou direto na API do Dropbox (token de acesso do app Dropbox)
$env:DROPBOX_ACCESS_TOKEN = "<token do Dropbox>"
python -m mabgeek_discord sync --dropbox --dropbox-root "/Sophia"

# Recortes opcionais
python -m mabgeek_discord sync --dest sophia-arquivo --guild-id <id> --channel-id <id> --limit 100
```

## Estrutura gerada

```text
<destino>/
  manifest.json                  # índice: arquivo, origem, tamanho, sha256
  <servidor>/<canal>/
    mensagens.json               # índice das mensagens lidas
    <AAAA-MM-DD>/<id>-<arquivo>  # anexos baixados
```

Execuções seguintes leem o `manifest.json` e **não baixam de novo** anexos já
arquivados (deduplicação por `attachment_id`).

## Arquitetura

- `mvp/domain.py` — slugs, caminho de arquivo, `ArchiveEntry`/`Manifest`.
- `mvp/ports.py` — `StoragePort` (Ports & Adapters).
- `mvp/storage.py` — adaptadores `LocalStorage` e `DropboxStorage`
  (API oficial de upload; token só de `DROPBOX_ACCESS_TOKEN`).
- `mvp/service.py` — `ReadonlySyncService` orquestra o fluxo.
- Token do Discord só de `DISCORD_BOT_TOKEN` e **nunca** enviado à CDN.

## Para uso real falta

1. Token válido do bot Sophia (com acesso de leitura aos canais) no ambiente.
2. Destino Dropbox: pasta sincronizada local **ou** app Dropbox com
   `DROPBOX_ACCESS_TOKEN` (escopo de escrita de arquivos).
3. Agendamento (cron/Agendador de Tarefas) se quiser sincronização periódica —
   o MVP roda sob demanda, sem Gateway nem banco de dados.

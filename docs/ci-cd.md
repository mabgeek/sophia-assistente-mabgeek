# CI/CD da Sophia

Integração contínua (CI) no GitHub e entrega contínua (CD) na VM:
ninguém precisa baixar zip nem substituir arquivos na mão. Mergeou na
`develop` com testes verdes, a VM atualiza sozinha em até 5 minutos.

> **Esteiras por ambiente** (desenvolvimento, teste, homologação e
> produção **blue/green**, com gates, OIDC/SSM, rollback e GMUD):
> ver [pipelines.md](pipelines.md). Este documento cobre a esteira
> de teste (CI) e a atualização atual da VM local, que continua
> valendo até a AWS subir e as esteiras de deploy serem ativadas.

## Como funciona

```text
PR / push ──► GitHub Actions (CI) ──► testes + varredura de segredos
push na develop ──► CI verde ──► artefato zip da baseline (aba Actions)
VM (timer a cada 5 min) ──► deploy/update.sh
    git pull (develop) ──► pip install ".[bot]"
    ──► reinicia sophia-bot + sophia-panel ──► checa /healthz
```

## CI — GitHub Actions (`.github/workflows/ci.yml`)

> **Workflows e permissão:** o CI já está ativo em
> `.github/workflows/ci.yml` (desde 2026-12-15). Cópias idênticas de
> todos os workflows também ficam em `deploy/github-actions-*.yml`:
> se a integração usada pelo time não tiver permissão de *workflows*
> no GitHub (erro 403 ao gravar `.github/workflows/*`), um admin copia
> os arquivos de `deploy/` para `.github/workflows/` uma única vez
> (pela interface: **Add file → Create new file** com o caminho
> `.github/workflows/<nome>.yml` colando o conteúdo, ou `git mv`
> local + push), ou concede a permissão *Workflows* ao
> app/integração nas configurações do repositório/organização.

Roda em todo **PR** e em **push para `develop`/`main`** (esteira de
teste, sem deploy — ver [pipelines.md](pipelines.md); branch
`release/*` é validada pelo PR e pela esteira de homologação):

1. Testes Python do back-end (`pytest`, fakes, sem rede/token real).
2. Testes do gerador de embeds (JS com Node e Python com `unittest`).
3. TypeScript do front-end (`tsc --noEmit`).
4. Varredura de segredos: arquivo `.env` versionado, chave privada,
   webhook do Discord com token e token de bot são barrados.
5. Em push para `develop` (só com tudo verde), gera o **artefato zip
   da baseline** (`sophia-baseline-develop-<sha>.zip`), disponível para
   download na aba **Actions** do GitHub por 14 dias. É cópia de
   segurança — a VM não precisa dele para atualizar.

Nenhum segredo é necessário no CI. Se um dia algum passo precisar de
credencial, ela vai em **Settings → Secrets and variables → Actions**
do repositório, nunca no código.

### SonarQube / SonarCloud (qualidade de código, opcional)

O job `sonar` do workflow analisa qualidade (bugs, vulnerabilidades,
*code smells*, duplicação e cobertura dos testes Python) usando o
[`sonar-project.properties`](../sonar-project.properties) da raiz.
**É opcional**: sem o secret `SONAR_TOKEN`, o job percebe, avisa no
log e pula a análise — o CI continua verde. Com o token cadastrado, a
análise roda em todo PR e push, já com `coverage.xml` gerado dos
testes.

Para ligar (uma única vez, pelo dono da conta/organização):

1. Criar o projeto no [SonarCloud](https://sonarcloud.io) (grátis
   para repositório público) importando
   `mabgeek/sophia-assistente-mabgeek` — ou apontar para um servidor
   SonarQube próprio.
2. Conferir `sonar.projectKey` e `sonar.organization` no
   `sonar-project.properties` com os valores que o SonarCloud mostrar
   (em SonarQube próprio, remover a linha `sonar.organization`).
3. Gerar o token de análise: no SonarCloud, **My Account → Security →
   Generate Token** (ou, no projeto, o assistente de configuração
   mostra o token).
4. Cadastrar no GitHub: repositório → **Settings → Secrets and
   variables → Actions → New repository secret**, nome
   `SONAR_TOKEN`, valor = token gerado. Para SonarQube próprio,
   cadastrar também a **variável** `SONAR_HOST_URL` com a URL do
   servidor (aba *Variables*).
5. Rodar o workflow de novo (push ou **Actions → CI → Run workflow**)
   e conferir o job **SonarQube (qualidade, opcional)** verde.

**Como ler o relatório:** no SonarCloud, abrir o projeto da Sophia —
a página inicial mostra o *Quality Gate* (aprovado/reprovado),
cobertura, duplicação e os problemas por severidade (Blocker →
Info), cada um com arquivo, linha e explicação de como corrigir. Em
PR, o Sonar comenta os problemas novos daquele PR. A regra da casa:
problema novo de severidade alta não entra — corrige na branch do PR
antes do merge, como qualquer teste vermelho.

O token é credencial: só no secret do GitHub, nunca no código, no
`sonar-project.properties` ou em card/chat. Se vazar, revogar no
SonarCloud e gerar outro.

## CD — atualização automática na VM

O modelo é *pull*: a VM busca a novidade, em vez de o GitHub entrar na
VM. Assim não há chave SSH nem segredo de deploy no GitHub, e funciona
atrás do NAT do VirtualBox. Um timer do systemd roda
[`deploy/update.sh`](../deploy/update.sh) a cada 5 minutos; sem commit
novo na `develop`, ele sai sem fazer nada. Se a instalação (ou os
testes, quando ligados) falhar, volta para o commit anterior e não
reinicia os serviços.

### Instalação na VM (uma única vez)

Pré-requisitos: Sophia já clonada em `~/sophia-assistente-mabgeek` com
`.venv` criado (ver [guia da VM](vm-guide.md)) e branch `develop`
limpa (sem alterações locais — o script só faz `git pull --ff-only`).

**1. Arquivo de ambiente com os segredos** (token e cia. saem dos
terminais e passam a sobreviver a reinício da VM):

```bash
sudo mkdir -p /etc/sophia
sudo nano /etc/sophia/sophia.env
sudo chmod 600 /etc/sophia/sophia.env
```

Conteúdo (valores reais só aqui, nunca no Git):

```ini
DISCORD_BOT_TOKEN=<token do bot>
DISCORD_CLIENT_ID=<client id>
DISCORD_CLIENT_SECRET=<client secret>
DISCORD_REDIRECT_URI=http://localhost:8000/auth/discord/callback
SOPHIA_SESSION_SECRET=<segredo longo aleatório>
SOPHIA_PANEL_HOST=0.0.0.0
SOPHIA_PANEL_PORT=8000
```

> `SOPHIA_PANEL_HOST=0.0.0.0` é para a VM local (redirecionamento de
> porta do VirtualBox). Em produção, use `127.0.0.1` atrás de proxy
> reverso HTTPS.

**2. Instalar os serviços systemd** (bot, painel e atualizador):

```bash
cd ~/sophia-assistente-mabgeek
git checkout develop && git pull
chmod +x deploy/update.sh
sudo cp deploy/sophia-bot.service deploy/sophia-panel.service \
        deploy/sophia-update.service deploy/sophia-update.timer \
        /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now sophia-bot sophia-panel sophia-update.timer
```

**3. Permitir o restart sem senha** (o atualizador roda como
`vagrant` e precisa reiniciar os dois serviços):

```bash
echo 'vagrant ALL=(root) NOPASSWD: /usr/bin/systemctl restart sophia-bot.service, /usr/bin/systemctl restart sophia-panel.service' \
  | sudo tee /etc/sudoers.d/sophia-update
sudo chmod 440 /etc/sudoers.d/sophia-update
```

**4. Conferir:**

```bash
systemctl status sophia-bot sophia-panel sophia-update.timer
journalctl -u sophia-update -n 20 --no-pager
curl http://127.0.0.1:8000/healthz
```

A partir daí: bot e painel sobem sozinhos quando a VM liga, e cada
merge na `develop` chega na VM em até 5 minutos, com restart
automático dos dois serviços. Não precisa mais abrir os dois
terminais SSH nem reconfigurar variáveis a cada reinício.

### Atualizar na hora (manual)

```bash
~/sophia-assistente-mabgeek/deploy/update.sh          # só se houver novidade
~/sophia-assistente-mabgeek/deploy/update.sh --force  # reinstala e reinicia
```

### Configuração do atualizador (ambiente)

| Variável | Padrão | Para quê |
|---|---|---|
| `SOPHIA_HOME` | pasta do clone | Onde está o repositório |
| `SOPHIA_BRANCH` | `develop` | Branch de deploy |
| `SOPHIA_PIP_EXTRAS` | `bot` | Extras do `pip install` (ex.: `bot,mongo,postgres`) |
| `SOPHIA_UPDATE_TESTS` | `0` | `1` roda `pytest` antes de reiniciar |
| `SOPHIA_PANEL_HEALTH_URL` | `http://127.0.0.1:8000/healthz` | Checagem de saúde do painel |

Para mudar alguma, edite `deploy/sophia-update.service` instalado
(`Environment=...`) e rode `sudo systemctl daemon-reload`.

### E webhook?

Webhook do GitHub disparando a atualização na hora exigiria expor um
endpoint HTTP na VM para a internet (porta aberta + segredo de
assinatura), o que não vale o risco numa VM doméstica atrás de NAT.
O timer de 5 minutos dá o mesmo efeito prático. Se um dia a Sophia
for para um servidor de verdade (AWS), aí sim: webhook ou deploy pelo
GitHub Actions com chave SSH em *secrets* do repositório.

## Como desativar

**Parar a atualização automática** (bot e painel continuam rodando na
versão atual):

```bash
sudo systemctl disable --now sophia-update.timer
```

Para religar: `sudo systemctl enable --now sophia-update.timer`.

**Parar bot e painel** (ex.: manutenção na VM):

```bash
sudo systemctl stop sophia-bot sophia-panel
sudo systemctl start sophia-bot sophia-panel   # voltar
```

**Desligar o CI** não é recomendado (é a rede de segurança dos PRs);
se for preciso, em **Settings → Actions → General** do repositório dá
para desabilitar os workflows — decisão do Tech Leader, registrada em
card.

## Troubleshooting

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| CI vermelho no PR | Teste quebrou ou segredo detectado | Abrir a aba **Actions** → execução → passo que falhou; corrigir na branch do PR |
| Varredura de segredos barrou | Token/webhook/chave no código | Remover do código, **rotacionar a credencial** no portal e usar variável de ambiente/secrets |
| VM não atualiza | Timer parado ou erro no script | `systemctl status sophia-update.timer` e `journalctl -u sophia-update -n 50 --no-pager` |
| `git pull não foi fast-forward` | Alteração local ou commit na VM | `git status` no clone; descartar/commitar a alteração e rodar `deploy/update.sh` |
| Bot/painel não reiniciam | Regra sudoers ausente | Conferir `/etc/sudoers.d/sophia-update` (passo 3 da instalação) |
| Painel não abre no Windows | Host só em `127.0.0.1` | `SOPHIA_PANEL_HOST=0.0.0.0` no `/etc/sophia/sophia.env` + `sudo systemctl restart sophia-panel` |
| Sophia offline após atualizar | Serviço caiu ou token inválido | `journalctl -u sophia-bot -n 50 --no-pager`; conferir token no `sophia.env` |
| Quero voltar uma versão | Merge problemático na `develop` | Reverter o merge no GitHub (PR de revert aprovado) — a VM pega a reversão no próximo ciclo; ou, na VM, `git reset --hard <sha-bom>` e desativar o timer até resolver |

## Docker

O CI também valida o **build da imagem Docker** (`docker build .`), para
o `Dockerfile` nunca quebrar sem ninguém ver. Na VM, a atualização pode
ser pelo timer/systemd (acima) ou por Docker
(`git pull && docker compose up -d --build`) — guia em
[docker.md](docker.md).

## Limitações

- O CD atualiza código e dependências; **não** cria bancos nem muda
  configuração do Developer Portal (intents, redirect) — isso continua
  manual, uma vez só.
- Alterações locais na VM bloqueiam o `git pull --ff-only`: o script
  para com erro no log (`journalctl -u sophia-update`) sem quebrar o
  que está rodando. Resolva com `git status` na pasta do clone.
- O artefato zip da baseline é gerado do código da `develop`; ele não
  substitui o `git pull` na VM nem carrega segredo algum.

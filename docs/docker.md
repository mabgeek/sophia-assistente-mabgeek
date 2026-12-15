# Docker — Sophia completa com um comando

Com Docker, **bot + painel + MongoDB + PostgreSQL** sobem juntos, sem
dois terminais abertos e sem instalar Python na VM. É a forma
recomendada de rodar a Sophia na VM do Sr. Cléo e, depois, em produção.

> Segredo nenhum vai para o Git: tudo fica no arquivo `.env` da VM
> (permissão `600`), criado a partir de [`.env.example`](../.env.example).

## O que sobe

| Serviço | O que é | Porta |
|---|---|---|
| `bot` | Sophia online no Gateway (`python -m mabgeek_discord bot`) | — |
| `panel` | Painel web de administração (SSO Discord) | `8000` |
| `mongodb` | Documentos (config por servidor, painéis de reação) | só interna |
| `postgres` | Relacional (botões de cargo) — modo `hybrid` | só interna |

Arquivos: [`Dockerfile`](../Dockerfile) (Python 3.12, instala
`.[bot,mongo,postgres]`, usuário não-root, healthcheck em `/healthz`),
[`docker-compose.yml`](../docker-compose.yml) (volumes nomeados,
healthchecks, `restart: unless-stopped`) e
[`.dockerignore`](../.dockerignore).

Os bancos **não** expõem porta para fora do Compose: só bot e painel
falam com eles, pela rede interna. Os dados ficam nos volumes
`sophia-mongodb-data` e `sophia-postgres-data` e sobrevivem a
`docker compose down` e a rebuilds.

## 1. Instalar o Docker na VM (Ubuntu, uma vez só)

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker $USER
```

Saia e entre de novo no SSH (para o grupo `docker` valer) e confira:

```bash
docker --version
docker compose version
```

## 2. Configurar e subir

```bash
cd ~/sophia-assistente-mabgeek
git checkout develop
git pull
cp .env.example .env
chmod 600 .env
nano .env        # preencha token, Client ID/Secret, segredo de sessão
                 # e troque as senhas dos bancos (iguais nas URIs)
docker compose up -d --build
docker compose ps
```

- A Sophia fica **verde** no Discord (serviço `bot`).
- O painel abre em `http://localhost:8000` no navegador do Windows
  (a porta 8000 da VM já está redirecionada no VirtualBox — ver
  [vm-guide.md](vm-guide.md)).
- Pré-requisitos do Developer Portal continuam os mesmos: Message
  Content Intent e Server Members Intent ligadas, Public Bot ligado,
  “Requer concessão de código OAuth2” desligado e redirect
  `http://localhost:8000/auth/discord/callback`.

> Ao migrar dos terminais para o Docker, pare bot e painel antigos
> antes (Ctrl+C nos dois PowerShell), senão duas Sophias ficam online
> com o mesmo token e a porta 8000 conflita.

## 3. Atualizar (nova versão na develop)

```bash
cd ~/sophia-assistente-mabgeek
git pull
docker compose up -d --build
docker compose ps
```

Só isso: rebuilda a imagem, recria bot e painel e mantém os volumes
(dados) intactos. Não precisa baixar zip nem abrir terminal para cada
processo — um comando atualiza tudo.

## 4. Logs, parar e reiniciar

```bash
docker compose logs -f bot        # log do bot (Ctrl+C sai do log)
docker compose logs -f panel      # log do painel
docker compose restart bot panel  # reinicia só a Sophia
docker compose down               # para tudo (dados ficam nos volumes)
docker compose up -d              # sobe de novo
```

`docker compose down -v` apaga também os volumes (bancos) — só use se
quiser começar do zero, sabendo que perde config/painéis salvos.

Como os serviços usam `restart: unless-stopped`, se a VM reiniciar o
Docker sobe bot, painel e bancos sozinhos — **sem terminal nenhum**.

## 5. Troubleshooting

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| `permission denied` no docker | Grupo `docker` ainda não aplicado | Sair/entrar no SSH; conferir `groups` |
| Painel não abre no Windows | Porta 8000 não redirecionada ou painel caído | `docker compose ps` e `docker compose logs panel`; conferir regra NAT 8000→8000 no VirtualBox |
| `port is already allocated` | Painel antigo ainda rodando no terminal | Ctrl+C no terminal antigo e `docker compose up -d` |
| Sophia offline | Token errado no `.env` ou bot caído | `docker compose logs bot`; conferir `DISCORD_BOT_TOKEN` no `.env` (sem mostrar para ninguém) |
| Erro de login no painel | Client Secret/redirect errados | Conferir `.env` e redirect no Developer Portal; `docker compose logs panel` |
| Bot/painel reiniciando | Banco não subiu ou senha divergente | `docker compose ps` (health dos bancos); senhas do `.env` precisam bater entre URIs e variáveis dos bancos |
| Mudou senha do banco e quebrou | Volume antigo guarda a senha original | Voltar a senha anterior ou `docker compose down -v` (apaga dados) e subir de novo |
| Quero voltar uma versão | Merge problemático | Reverter o merge no GitHub (PR de revert) e rodar o passo 3; ou `git checkout <sha-bom>` + `docker compose up -d --build` |

## Limitações

- O `.env` é o cofre local: quem tem acesso à VM lê os segredos.
  Mantenha `chmod 600` e nunca cole o conteúdo em chat/captura.
- Produção de verdade ainda pede HTTPS (proxy reverso) na frente do
  painel e redirect OAuth2 com o domínio final — ver
  [admin-panel.md](admin-panel.md).
- O MER/SGBD definitivo segue a definir por Cléo Gomes e Michel
  Piroutek; o Compose usa MongoDB + PostgreSQL no modo `hybrid` já
  implementado (ver [database.md](database.md)).

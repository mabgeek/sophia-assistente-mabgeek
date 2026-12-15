# Guia completo: Sophia numa VM (VirtualBox + Ubuntu)

Passo a passo para iniciante, do zero até a Sophia **online** e o **painel de
administração** aberto no navegador. Este guia nasceu da instalação real feita
em 14/12/2026 — cada armadilha encontrada no caminho está registrada aqui.

> **Resumo do que vamos fazer:** criar uma máquina virtual Ubuntu no
> VirtualBox, conectar nela por SSH, instalar a Sophia, configurar o
> aplicativo no Discord Developer Portal e subir dois processos: o **bot**
> (Sophia online) e o **painel** (site de administração).

---

## 1. Criar a VM no VirtualBox

1. Instale o [VirtualBox](https://www.virtualbox.org/) no Windows.
2. Crie uma VM Ubuntu 64-bit (ex.: nome `sophia-mabgeek`), com pelo menos
   **2 GB de RAM** e **2 processadores**. Mais memória = inicialização mais
   rápida (2 GB funciona, mas a volta de estado salvo é lenta).
3. Use uma imagem Ubuntu Server/Vagrant ou instale o Ubuntu normalmente.
   - Imagem Vagrant: usuário **`vagrant`**, senha **`vagrant`**.
   - Ubuntu comum: usuário e senha são os criados na instalação (não existe
     senha padrão).
4. A VM é **somente terminal** (sem área de trabalho gráfica) — é assim mesmo,
   o bot não precisa de tela gráfica. Não existe comando `start`: ao fazer
   login, o Ubuntu já está inicializado.

### Rede (NAT) e redirecionamento de portas

A rede da VM fica em **NAT**: ela enxerga a internet, mas o Windows não
enxerga a VM diretamente. Por isso criamos duas regras de redirecionamento:

| Nome | Protocolo | IP do hospedeiro | Porta do hospedeiro | IP do convidado | Porta do convidado |
|---|---|---|---|---|---|
| `ssh` | TCP | (vazio ou `127.0.0.1`) | `2222` | `10.0.2.15` | `22` |
| `painel` | TCP | (vazio ou `127.0.0.1`) | `8000` | `10.0.2.15` | `8000` |

`10.0.2.15` é o IP típico da VM em NAT — confirme dentro da VM com
`hostname -I` (**I maiúsculo**; com i minúsculo dá erro).

**Onde editar:**

- **VM desligada:** selecione a VM → **Configurações → Rede → Avançado →
  Redirecionamento de Portas → +**.
- **VM ligada:** a tela de Configurações fica bloqueada para edição. Use o
  menu da janela da VM: **Dispositivos → Rede → Configurações de Rede →
  Redirecionamento de Portas** — por esse caminho dá para editar com ela
  ligada.

⚠️ **Não troque os IPs:** o IP da VM (`10.0.2.15`) vai na coluna
**IP do Convidado**; a coluna **IP do Hospedeiro** fica vazia ou `127.0.0.1`.

---

## 2. Copiar e colar (e a alternativa recomendada: SSH)

Copiar do Windows e colar dentro da janela da VM costuma falhar. Duas saídas:

**Opção A — área de transferência compartilhada:**
menu **Dispositivos → Área de Transferência Compartilhada → Bidirecional**.
Copie no Windows com **Ctrl+C** e cole no terminal da VM com
**Ctrl+Shift+V** (não Ctrl+V). Se não funcionar, faltam os Guest Additions;
colar com o botão direito do mouse ou **Shift+Insert** às vezes resolve.

**Opção B — SSH pelo PowerShell (recomendada):**
você usa o terminal do Windows, onde copiar/colar funciona normal.

```powershell
ssh -p 2222 vagrant@127.0.0.1
```

Senha: `vagrant`. Se perguntar `Are you sure...`, digite `yes`.
Note: o endereço é **`127.0.0.1`**, não o IP da VM — o redirecionamento de
porta faz a ponte. Conectar direto em `10.0.2.15` dá timeout.

---

## 3. Instalar Git, Python e a Sophia

Dentro da VM (pelo SSH):

```bash
sudo apt update
sudo apt install -y git python3 python3.12-venv
git clone https://github.com/mabgeek/sophia-assistente-mabgeek.git
cd sophia-assistente-mabgeek
git checkout develop
python3 -m venv .venv
.venv/bin/pip install ".[bot]"
```

> Se aparecer `ensurepip is not available`, faltou o pacote
> `python3.12-venv`: instale com `sudo apt install -y python3.12-venv`,
> apague a pasta `.venv` (`rm -rf .venv`) e repita a criação do ambiente.

Teste rápido (sem token ainda):

```bash
PYTHONPATH=src python3 -m mabgeek_discord --help
```

Deve listar os comandos: `guilds`, `channels`, `messages`, `download`,
`sync`, `bot`, `invite-url`, `panel`...

> O `PYTHONPATH=src` é necessário porque o pacote vive na pasta `src/`.
> Sem ele: `No module named mabgeek_discord`.

---

## 4. Configurar o aplicativo no Discord Developer Portal

Abra <https://discord.com/developers/applications>, entre com a conta dona do
bot e abra a aplicação da **Sophia**.

### 4.1 Token do bot

Menu **Bot** (à esquerda) → botão **Redefinir token** → confirme → **Copiar**.

⚠️ **Não confunda:**

- **Chave pública** (tela Informações gerais) — não serve para conectar.
- **Client Secret** (tela OAuth2) — é para o login do painel, não para o bot.
- **Token do bot** — fica no menu **Bot**, é mais longo e tem pontos
  separando as partes. É esse que conecta a Sophia.

Redefinir o token invalida o anterior na hora.

### 4.2 Intenção de conteúdo da mensagem

Na mesma tela **Bot**, em **Intenções de gateway privilegiadas**, ligue
**“Intenção de conteúdo da mensagem”** (Message Content Intent) e clique em
**Salvar alterações**. As outras intenções podem ficar desligadas. Sem isso,
os comandos `!ping`/`!status` não funcionam.

### 4.3 Bot público

Ainda em **Bot**, ligue **“Bot público”** e salve — é o que permite qualquer
pessoa adicionar a Sophia ao servidor dela pelo link de convite.

### 4.4 OAuth2 (login do painel)

Menu **OAuth2**:

- Anote o **ID do cliente** (Client ID) e o **Client Secret**.
- Em **Redirecionamentos**, adicione exatamente:
  `http://localhost:8000/auth/discord/callback` e salve.

---

## 5. Colocar o token na VM (sem aparecer na tela)

```bash
read -s DISCORD_BOT_TOKEN; export DISCORD_BOT_TOKEN
```

A tela fica esperando: cole o token com **Ctrl+V** (no PowerShell/SSH) e
aperte **Enter**. Nada aparece enquanto cola — é assim mesmo.

Regras de ouro:

- **Nunca cole o token junto do comando** (ex.: depois de `export`). Cole só
  quando o `read -s` estiver esperando.
- **Nunca mande captura de tela com o token aparecendo**, nem cole o token em
  chat, card ou arquivo.
- Se colar errado, é só repetir o comando.

Teste a conexão:

```bash
PYTHONPATH=src python3 -m mabgeek_discord guilds
```

Se listar os servidores (ex.: `MAB GEEK`), conectou 🎉

---

## 6. Subir o bot e o painel (dois terminais)

Bot e painel são **dois programas separados**; cada um ocupa um terminal
enquanto roda. Abra **duas janelas do PowerShell**, conecte por SSH nas duas
(`ssh -p 2222 vagrant@127.0.0.1`) e:

### Terminal 1 — bot (Sophia online)

```bash
cd ~/sophia-assistente-mabgeek
read -s DISCORD_BOT_TOKEN; export DISCORD_BOT_TOKEN
PYTHONPATH=src .venv/bin/python -m mabgeek_discord bot
```

Ela aparece **online** (verde) no Discord. Teste no servidor: `!ping`,
`!status` e mencionar a Sophia. Para parar: **Ctrl+C**.

### Terminal 2 — painel de administração

```bash
cd ~/sophia-assistente-mabgeek
export DISCORD_CLIENT_ID=<ID do cliente do portal>
read -s DISCORD_CLIENT_SECRET; export DISCORD_CLIENT_SECRET
export DISCORD_REDIRECT_URI=http://localhost:8000/auth/discord/callback
export SOPHIA_SESSION_SECRET=$(python3 -c "import secrets; print(secrets.token_hex(32))")
read -s DISCORD_BOT_TOKEN; export DISCORD_BOT_TOKEN
export SOPHIA_COOKIE_SECURE=false
PYTHONPATH=src python3 -m mabgeek_discord panel
```

Depois abra no navegador do Windows: <http://localhost:8000> e entre com o
Discord. (Isso só funciona com a regra de porta `8000` criada no passo 1.)

> `SOPHIA_COOKIE_SECURE=false` é só para teste local em `http://localhost`.
> Em produção (HTTPS), não defina essa variável.

---

## 7. Problemas comuns (troubleshooting)

| Sintoma | Causa provável | Solução |
|---|---|---|
| `401 Unauthorized` | Token errado, antigo ou copiado incompleto | Gere um token novo (menu **Bot → Redefinir token**), copie e cole de novo, sem aspas/espaços |
| `Variável de ambiente DISCORD_BOT_TOKEN não definida` | Token colado junto do comando ou em outro terminal | Rode `read -s DISCORD_BOT_TOKEN; export DISCORD_BOT_TOKEN` e cole quando a tela esperar, **no mesmo terminal** que vai rodar o bot |
| `No module named mabgeek_discord` | Faltou o `PYTHONPATH` | Prefixe o comando com `PYTHONPATH=src` |
| `hostname: invalid option -- 'i'` | `hostname -i` com i minúsculo | Use `hostname -I` (**I maiúsculo**) |
| `Connection reset` / timeout no SSH | VM ainda subindo, ou endereço errado | Espere a VM chegar na tela de login e conecte em `127.0.0.1` porta `2222` (não no IP da VM) |
| VM demora muito para voltar | Pouca RAM + retorno de estado salvo | Espere alguns minutos; se travar, **Máquina → Reiniciar**. Considere aumentar a RAM da VM |
| Bot/painel pararam depois de reiniciar a VM | Variáveis de ambiente somem ao reiniciar | Configure as variáveis de novo (passos 5 e 6) — ou use systemd (passo 8) |
| Sophia aparece offline | Só o painel está rodando, ou o bot caiu | Suba o bot no Terminal 1; o MVP somente leitura (`guilds`, `sync`) não mantém ela online |
| `discord.py não instalado` | Ambiente virtual sem o extra `[bot]` | `.venv/bin/pip install ".[bot]"` e rode com `.venv/bin/python` |
| Janela de Configurações não edita | VM ligada | Edite via **Dispositivos → Rede** com ela ligada, ou desligue a VM |

---

## 8. Próximo passo: subir sozinho (systemd)

Para não precisar abrir terminais toda vez, instale os serviços systemd de
exemplo em [`deploy/`](../deploy/):

- `deploy/sophia-bot.service` — bot online, reinicia sozinho.
- `deploy/sophia-panel.service` — painel de administração.

Os segredos ficam num arquivo de ambiente protegido
(`/etc/sophia/sophia.env`, permissão `600`), nunca no código. Detalhes em
[bot-online.md](bot-online.md) e [admin-panel.md](admin-panel.md).

E para **atualizar sozinho** a cada merge na `develop` (sem baixar zip
nem abrir terminal), instale também o atualizador automático —
passo a passo completo em [ci-cd.md](ci-cd.md).

## 9. Alternativa recomendada: Docker (sem terminais)

Em vez de dois terminais SSH (bot numa janela, painel na outra), a
Sophia completa sobe com **um comando** e volta sozinha se a VM
reiniciar:

```bash
docker compose up -d --build   # bot + painel + MongoDB + PostgreSQL
```

Instalação do Docker na VM, `.env`, atualização, logs e
troubleshooting em [docker.md](docker.md). Ao migrar, pare antes bot e
painel dos terminais (Ctrl+C) para não duplicar a Sophia online.

---

## Referências

- [Bot online (Gateway)](bot-online.md) — comandos, button roles, systemd.
- [Painel de administração](admin-panel.md) — telas, API, segurança.
- [Sophia em qualquer servidor](multi-server.md) — link de convite e
  configuração por servidor.
- [SSO com Discord](sso-discord.md) — fluxo OAuth2 em detalhes.
- [Docker](docker.md) — Sophia completa com um comando, sem terminais.
- [Operação](operations.md) — token, rotação e segurança.

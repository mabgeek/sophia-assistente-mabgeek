# Front-end da Sophia — identidade visual, telas e implementação

Documento de registro da proposta e da primeira implementação das telas da
aplicação bot Sophia (MAB GEEK), para o time acompanhar decisões e próximos passos.

## Histórico e aprovação

- **2026-12-16** — Rebeca Gomes (design/front-end) pediu a proposta de janelas
  da aplicação, uma identidade visual bem chamativa e ilustrada (no espírito de
  sites de bots populares de Discord, como o da Loritta, com mascote original),
  página principal com menus, login via SSO do Discord, menu lateral no canto
  esquerdo e, ao clicar em uma funcionalidade, ela abrir para uso do lado direito.
- A proposta foi enviada ao canal `#sophia-assistente-mabgeek` no Slack,
  marcando Sr. Cléo, Dohko, Nones e Michel, com três imagens: identidade
  visual, página principal e painel logado (Cargos por reação aberto à direita).
- **Sr. Cléo aprovou a proposta** ("adorou", comunicado diretamente à Rebeca em
  2026-12-16). Com a aprovação, Rebeca autorizou a implementação.
- Cards de desenvolvimento criados no Trello, quadro **MAB GEEK —
  Desenvolvimento**, seguindo a metodologia Kanban da wiki (todo trabalho ganha
  cartão antes de começar).

## Identidade visual

- **Mascote:** Sophia, assistente anime de cabelo violeta com mechas ciano,
  presilha de coruja (sabedoria = *sophia*) e headset geek. Avatar do bot com
  o rosto dela.
- **Paleta:** rosa-choque `#FF42AA`, roxo `#8B32FF`, ciano neon `#00D9FF`,
  rosa suave `#FF8DDD`, roxo profundo `#2A0A5E` para menus e textos.
- **Tipografia:** arredondada e divertida nos títulos (Baloo 2), legível nos
  textos (Nunito). Slogan: *"Sua comunidade no Discord, organizada com sabedoria!"*
- **Tom:** jovem, geek, seguro, fácil de usar e 100% personalizável.
- As imagens da proposta (brand board, página principal e painel) foram
  geradas como referência visual; os arquivos finais da mascote devem ser
  versionados no repositório quando aprovados em definitivo.

## Telas propostas (MVP)

### Página principal pública

- Topo com logo e menus: Início, Funcionalidades, Comandos, Planos e Suporte.
- Botões de destaque: **Entrar com Discord** (SSO) e **Adicionar ao Discord**.
- Hero ilustrada com a mascote, cartões de funcionalidades, busca de comandos,
  planos (Grátis, Premium mensal R$ 29,90, Premium anual 12× R$ 25,90) e suporte.

### Login via SSO do Discord

- OAuth2 do Discord (`identify guilds`): o usuário autoriza, volta para o
  painel e escolhe o servidor (guild) que vai gerenciar.
- O Client ID é configurado em `frontend/config.js`; sem ele, o painel abre em
  modo demonstração. A troca do `code` por sessão é responsabilidade do back-end.

### Painel logado

- **Menu lateral fixo no canto esquerdo**, filtrado por perfil/permissão
  (matriz de responsabilidade): Visão geral, Comunidade, Moderação, Segurança,
  Suporte, Conteúdo, Engajamento, Voz, Registros, Conta e Plano.
- **Ao clicar em uma funcionalidade, ela abre para uso do lado direito**, sem
  sair do painel. Topo direito mostra usuário conectado e seletor de servidor.
- Janelas: Visão geral (métricas), Comunidade (cargos por reação com prévia ao
  vivo do embed, escolha exclusiva *unique*, canal de publicação, salvar e
  publicar), Moderação (antispam, palavras bloqueadas, ações), Segurança
  (matriz de permissões), Suporte (tickets), Conteúdo (embeds e mensagens
  programadas com prévia), Engajamento (boas-vindas com prévia e níveis),
  Voz (canais e estatísticas), Registros (logs/auditoria), Conta e Plano
  (assinatura mensal/anual).

## Implementação entregue nesta branch

Pasta `frontend/` com aplicação estática sem dependências de build:

- `index.html` — estrutura da página principal e do painel.
- `styles.css` — identidade visual aplicada (paleta, degradês, cartões).
- `app.js` — navegação, busca de comandos, fluxo de login SSO, menu lateral,
  módulos do painel e persistência local (localStorage) das configurações.
- `config.js` — configuração pública (Client ID do Discord, redirect, API).

Para rodar localmente: sirva a pasta `frontend/` com qualquer servidor estático
(ex.: `python3 -m http.server -d frontend 8080`) e abra `http://localhost:8080`.

### Entrega funcional para teste (2026-12-16)

- **Ambiente de teste para o Sr. Cléo:** link público do protótipo navegável
  enviado no Slack `#sophia-assistente-mabgeek`, com roteiro de teste de
  2 minutos (página principal → Entrar com Discord → Autorizar → menu lateral
  → funcionalidades à direita → salvar alterações).
- **API do painel** em `backend/panel_api.py` (somente biblioteca padrão):
  serve o front-end e expõe `GET /api/health`, `GET /api/state`,
  `PUT /api/state/<chave>`, `POST /api/tickets` e
  `POST /api/auth/discord/callback` (troca do code OAuth2, requer
  `DISCORD_CLIENT_ID`/`DISCORD_CLIENT_SECRET` no ambiente). Persistência em
  JSON local; o front-end sincroniza cargos, tickets, boas-vindas e módulo
  atual com a API quando ela está no ar, com fallback para localStorage.
- **Testes:** `tests/test_panel_api.py` (unittest, sem rede).
- **Como rodar tudo junto:** `python3 backend/panel_api.py` e abrir
  `http://localhost:8080`.
- **Segurança (revisão do Paulo/Dohko):** `backend/panel_api.py` é apenas apoio
  do protótipo/demonstração — escuta em `127.0.0.1` por padrão, escritas só de
  loopback ou com `SOPHIA_PANEL_TOKEN`, e a tela sinaliza "Modo demonstração".
  A API real é a existente em `src/mabgeek_discord` (SSO Discord + CSRF + RBAC),
  consumida pelo front-end TypeScript por `guild_id`, sem API paralela sem
  autenticação em ambiente exposto.

### Ajustes pedidos pelo Sr. Cléo no teste (2026-12-16)

- Usuário logado via SSO do Discord no topo, com avatar/presença e menu de conta.
- Tema claro/escuro e internacionalização PT-BR/EN/ES.
- Sem botões laranja e sem botão Painel no topo: apenas 3 botões centrais —
  rosa **Convidar a Sophia** (convite do bot, fluxo separado), verde **Saiba
  mais** e roxo **Visão do cliente** (exige SSO antes, se deslogado).
- **Entrar com Discord é só autenticação**, sem convidar/instalar o bot.
- Após o login, **janela de escolha do servidor** (servidores onde é admin,
  com status da Sophia) antes de entrar no painel/gestão.

## Próximos passos

1. Configurar a aplicação no Discord Developer Portal (Client ID + redirect)
   e o endpoint de back-end que troca o `code` do OAuth2 por sessão.
2. Ligar os módulos à API da Sophia (dados por `guild_id`), começando por
   Cargos por reação e Boas-vindas.
3. Filtrar o menu lateral pela matriz de responsabilidade (perfil × permissão).
4. Versionar os arquivos finais da mascote/identidade e substituir os emojis
   de referência pelas ilustrações oficiais.
5. Mover os cards do Trello conforme o estado real (Kanban) e registrar
   decisões neste documento.

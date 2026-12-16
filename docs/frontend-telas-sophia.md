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
  planos (Grátis, Premium Básico R$ 34,99/mês, Premium Completo
  R$ 59,99/mês — tabela oficial do Sr. Cléo, 2026-12-16) e suporte.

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
- **API paralela removida (revisão do Dohko, 2026-12-16):** a API local de
  apoio ao protótipo (`backend/panel_api.py` + `tests/test_panel_api.py`)
  foi **removida deste PR** antes do merge. Ela servia só para o teste
  local inicial; a API real é a existente em `src/mabgeek_discord`
  (SSO Discord + CSRF + RBAC), consumida pelo front-end TypeScript por
  `guild_id`, sem API paralela sem autenticação.
- **Como testar localmente:** `cd frontend && npm ci && npm run build &&
  python3 -m http.server 8080` e abrir `http://localhost:8080` — sem
  back-end na mesma origem, abre em **modo demonstração sinalizado**;
  com o back-end real, usa a sessão/contrato por `guild_id`.

### Ajustes pedidos pelo Sr. Cléo no teste (2026-12-16)

- Usuário logado via SSO do Discord no topo, com avatar/presença e menu de conta.
- Tema claro/escuro e internacionalização PT-BR/EN/ES.
- Sem botões laranja e sem botão Painel no topo: apenas 3 botões centrais —
  rosa **Convidar a Sophia** (convite do bot, fluxo separado), verde **Saiba
  mais** e roxo **Painel de controle** (exige SSO antes, se deslogado; ao clicar,
  redireciona para a janela de escolha dos servidores do usuário
  autenticado e só depois exibe a janela do cliente daquele servidor).
- **Entrar com Discord é só autenticação**, sem convidar/instalar o bot.
- Após o login, **janela de escolha do servidor** (servidores onde é admin,
  com status da Sophia) antes de entrar no painel/gestão.

## Migração para TypeScript e integração real (2026-12-16)

Na ordem combinada com o Dohko (TypeScript → sinalização do modo
demonstração → API por `guild_id`), com a API pronta nos PRs nº 32 e nº 33
(mergeados na `develop`: bootstrap, módulos por `guild_id`, sessão
persistente rolante de 7 dias, CSRF nas escritas, RBAC por `guild_id`,
breadcrumb e estado no servidor):

- **TypeScript:** as telas saíram de `frontend/app.js`/`config.js` para
  `frontend/src/app.ts` + `frontend/src/api.ts` (cliente tipado do
  contrato), seguindo a stack existente (`frontend/package.json`,
  `src/index.ts` sem alteração). `tsconfig.app.json` compila o app do
  navegador (ESM) para `dist/app/`; o CI continua rodando `tsc --noEmit`.
- **Modo demonstração sinalizado:** só quando não há back-end alcançável
  na mesma origem (protótipo estático) — banner na tela e dados de exemplo
  só em memória. Com back-end, `401` mostra a página pública com login e
  `403` deixa o painel somente leitura; nenhum dado fictício como real.
- **API por `guild_id`:** bootstrap (usuário, CSRF, guilds administráveis,
  catálogo de módulos, breadcrumb, estado e preferências), módulos
  `GET /api/guilds/<guild_id>/modules/<modulo>`, estado
  `GET|PUT /api/frontend/state` e escritas existentes com `X-CSRF-Token`
  (config/boas-vindas, criar/publicar painel de cargos por reação).
  Sem token no front nem no proxy; nada de sessão/estado/formulário em
  `localStorage`/`sessionStorage` — o não salvo é perdido (regra do Dohko).
- **Publicação (Paulo):** Caddy same-origin repassando o cookie de sessão,
  sem token no proxy; painel somente leitura até o go-live.
- A API local do protótipo foi removida do PR (revisão do Dohko); nada de
  API paralela — só o contrato real por `guild_id`.

## Matriz comparativa Loritta × Sophia (pedido do Sr. Cléo, 2026-12-16)

O Sr. Cléo pediu implementar na Sophia o máximo de funcionalidades do bot
Loritta (referência de mercado citada por ele). A matriz abaixo é um
levantamento de **categorias de funcionalidade** para priorização com o
Dohko — sem copiar marca, personagem, textos ou telas da Loritta; a Sophia
mantém identidade, mascote e textos próprios. "Viabilidade" considera o
contrato atual por `guild_id` (bootstrap + módulos + escritas existentes):
**alta** = cabe no contrato/config por servidor; **média** = precisa de
módulo/endpoint novo no back-end com persistência por `guild_id`;
**baixa** = depende de gateway/voz, economia transacional ou integrações
externas. Liberação por etapas no ambiente de teste, validando com o
Sr. Cléo a cada etapa. **Ordem proposta pelo Paulo a partir do resumo do
catálogo da Loritta compartilhado no Slack: núcleo vendável primeiro** —
o que uma comunidade paga para ter (painel, boas-vindas, cargos,
moderação, suporte, conteúdo, registros e plano) antes de diversão,
economia e jogos. O levantamento completo do catálogo, quando o Paulo
compartilhar, deve ser cruzado com as telas atuais (front/UX) e esta
matriz revisada linha a linha.

| Funcionalidade (categoria) | Sophia hoje | Viabilidade no contrato atual | Prioridade sugerida |
|---|---|---|---|
| Página principal + painel web por servidor | Já temos | Alta (entregue) | — |
| Login SSO Discord + escolha do servidor | Já temos | Alta (entregue) | — |
| Boas-vindas/despedida personalizáveis | Já temos (Engajamento) | Alta (entregue) | — |
| Cargos por reação (modo unique) e botões de cargo | Já temos (Comunidade) | Alta (entregue) | — |
| Logs/auditoria do servidor | Já temos (Registros) | Alta (entregue) | — |
| Planos/assinatura (catálogo) | Parcial (sem assinatura ativa) | Média (cobrança) | P2 |
| Tema claro/escuro e idiomas | Parcial (PT-BR/EN/ES nos textos principais) | Alta | P1 |
| Moderação: antispam, links, palavras bloqueadas, punições | Falta no back-end (módulo `moderacao` vazio) | Média (módulo novo + gateway) | P1 |
| Verificação/antirraid (captcha, autorole) | Falta | Média | P1 |
| Suporte: tickets | Falta no back-end (módulo `suporte` vazio) | Média | P1 |
| Conteúdo: embeds e mensagens programadas no servidor | Parcial (gerador de embeds; agendamento só local) | Média | P1 |
| Níveis/XP e ranking | Falta | Média (persistência por guild) | P1 |
| Sugestões, enquetes e votações | Falta | Média | P1 |
| Comandos customizados por servidor | Falta | Média | P2 |
| Lembretes e aniversários | Falta | Média (agendador no servidor) | P2 |
| Perfil/cartão do usuário e reputação | Parcial (Conta) | Média | P2 |
| Economia: moedas, loja, recompensas | Falta | Baixa (transacional, antifraude) | P2 |
| Notificações de redes sociais (lives/vídeos) | Falta | Baixa (integrações externas) | P2 |
| Utilidades (info de servidor/usuário, avatar) | Parcial | Alta | P2 |
| Voz: estatísticas e canais temporários | Falta no back-end (módulo `voz` vazio) | Média | P2 |
| Música em canais de voz | Falta | Baixa (infra/licenciamento) | P3 |
| Jogos, diversão e minigames | Falta | Média | P3 |
| Escolha de servidor em cards (ícone, papel, favorito, configurar) | Já temos (favorito persistido no servidor via `favorite_guild_ids`, PR nº 35) | Alta | — |
| Menu lateral por seções da conta (servidores, premium, app companheiro) | Parcial (seções no front, estado vazio honesto) | Média | P2 |
| App companheiro ("de bolso") | Falta | Baixa (novo cliente) | P3 |
| Economia com moeda própria, lojinha e recompensa diária | Falta (equivalente Sophia: "Estrelas da Sophia") | Baixa (transacional, antifraude) | P2 |
| Personalização de perfil (layout, background, insígnias, coleções, predefinições, itens, mascotes) | Falta (seções no front) | Média (persistência por usuário + artes próprias) | P2 |
| Notificações personalizáveis | Falta (seção no front) | Média | P2 |
| Par ideal (compatibilidade entre perfis) e reputações | Falta (seções no front) | Média | P3 |
| Chaves de API para desenvolvedores | Falta (seção no front; exige desenho de segurança próprio) | Baixa | P3 |
| Diretrizes da comunidade no painel | Parcial (seção no front) | Alta | P2 |
| Sorteios | Falta (fora do MVP original — reavaliar com Sr. Cléo/Dohko) | Média | P3 |

Nesta entrega já entrou no front o que o contrato permite: módulos reais
(Visão geral, Comunidade com criar/publicar painel de cargos por reação e
toggles de config, Segurança, Engajamento com salvar boas-vindas,
Registros, Conta, Plano com catálogo) e estado vazio honesto nos módulos
sem back-end. O restante segue priorizado acima, para o Dohko validar a
ordem por viabilidade no contrato `guild_id` e liberar por etapas.

### Referências visuais enviadas pela Rebeca (dashboard)

Capturas de referência do dashboard da Loritta enviadas pela Rebeca em
2026-12-16: janela "Escolha um Servidor" com contagem de servidores
configuráveis/total e cards em 2 colunas (ícone, nome, papel
Dono/Administrador, estrela de favorito e botão de configurar); menu
lateral com seções de conta, economia, personalização e miscelânea.
Incorporado com identidade própria da Sophia, sem copiar marca,
personagem ou textos: a janela de escolha de servidores ganhou contagem,
cards em 2 colunas, papel, favorito e botão "Configurar"; o menu lateral
ganhou as seções equivalentes da Sophia (Sua conta, Estrelas da Sophia,
Personalização e Comunidade) abrindo estado vazio honesto até o back-end
existir. Núcleo vendável continua primeiro na meta de janeiro; economia,
personalização e app companheiro ficam para depois dele.

### Referências públicas consultadas (vídeos, imagens e tutoriais)

Pedido complementar do Sr. Cléo (2026-12-16, 02:08): usar vídeos, imagens
e tutoriais da Loritta como referência e **meta de janeiro** para o máximo
de funcionalidades. Referências públicas localizadas para estudo de
categorias/fluxos (consultar as imagens e telas nas próprias páginas, sem
copiar marca, personagem, textos ou layout):

- Tutorial de instalação, configuração no painel e comandos:
  <https://thelinuxcode.com/add-and-use-loritta-bot-on-discord/>
  (moderação, música, minigames, níveis, dashboard, comandos customizados).
- Comparativo de funcionalidades (economia, perfis, reputação, tickets,
  cargos por reação, boas-vindas, idiomas):
  <https://peakbot.pro/compare/loritta>
- Boas-vindas/despedida com templates e painel web:
  <https://psverso.com.br/listas/bots-de-boas-vindas-do-discord/>
- Categorias de comandos e dashboard (moderação, níveis, música, diversão):
  <https://www.saashub.com/compare-mee6-vs-loritta-bot>
- Tutorial em vídeo de boas-vindas no Discord (referência de fluxo):
  <https://www.youtube.com/watch?v=nIPRz9IdNlY>

Não foi localizado vídeo oficial confiável da Loritta nesta busca; quando o
Paulo/Sr. Cléo indicarem vídeos/imagens específicos, anexar os links aqui e
revisar a matriz. Nenhuma imagem de terceiro foi versionada neste
repositório.

### Meta de janeiro (etapas sugeridas)

Meta registrada pelo Sr. Cléo: avançar em **janeiro/2027** para o máximo de
funcionalidades da matriz, liberando por etapas no ambiente de teste e
validando com ele a cada etapa. Ordem sugerida (Dohko valida por
viabilidade no contrato `guild_id`):

1. **Semana 1 — núcleo vendável:** moderação (automod/punições) e suporte
   (tickets) com endpoints por `guild_id`; front troca o estado vazio.
   É o que falta para o pacote vendável ficar completo junto do que já
   existe (painel, boas-vindas, cargos por reação, registros, plano).
2. **Semana 2 — P1 engajamento:** conteúdo (embeds/mensagens programadas no
   servidor) e níveis/XP com ranking e cargos por nível.
3. **Semana 3 — P1 comunidade:** verificação/autorole, sugestões e
   enquetes; idiomas completos nas telas principais.
4. **Semana 4 — fechamento:** polimento UX/ilustração, testes, documentação
   e validação do Sr. Cléo no ambiente de teste para o go-live.
5. **Depois de janeiro — P2/P3:** comandos customizados, lembretes,
   aniversários, perfil/reputação, economia, notificações sociais, voz,
   música, jogos e sorteios (reavaliando o fora-do-MVP original).

## Próximos passos

1. Dohko validar a matriz acima e a ordem P1 (moderação, suporte, conteúdo,
   níveis/XP) com o Sr. Cléo; cada módulo novo nasce com endpoint por
   `guild_id`, RBAC e CSRF, e o front troca o estado vazio pelos dados reais.
2. Publicar atrás do Caddy same-origin (cookie repassado, sem token no
   proxy), painel somente leitura até o go-live; depois liberar escritas.
3. Filtrar o menu lateral pela matriz de responsabilidade (perfil × permissão).
4. Versionar os arquivos finais da mascote/identidade e substituir os emojis
   de referência pelas ilustrações oficiais.
5. Mover os cards do Trello conforme o estado real (Kanban) e registrar
   decisões neste documento.

### Leva de 2026-12-16 (madrugada) — onboarding, painéis e módulos prontos

CI do PR nº 31 verificada verde nesta leva (Testes e verificações, Build
da imagem Docker e SonarQube com sucesso; artefato zip da baseline
pulado). Implementado no código TypeScript do repositório o que o
protótipo/ambiente de teste já tinha validado:

- **Onboarding da Casa da Sophia** a partir do banner na janela de
  escolha de servidores: convite da comunidade, conectar contas externas
  (Twitch/YouTube), cards de preferências de notificação (novidades,
  status, ao vivo, coleções, sorteios, drops, bastidores, lojinha),
  leitura e concordância obrigatória com as regras e boas-vindas com
  resumo, guia de links (regras, FAQ, suporte, status, novidades,
  sugestões/bugs, fan art) e comandos em destaque (`/limpar`, `/ship`,
  `/ajuda`). Identidade e textos próprios, sem copiar a referência.
- **Painéis Sonhos/Personalização/Miscelânea funcionais no modo
  demonstração sinalizado** (só em memória): Lojinha de Estrelas com
  saldo e compra, recompensa diária (+200, uma vez), notificações,
  layout/background/predefinições de perfil com prévia, insígnias,
  coleções, lojinha de itens, mascotes, par ideal (`/ship` com valor
  editável), reputações, chaves de API de demonstração (mascaradas,
  nenhuma chave real) e diretrizes. Com back-end e sem endpoint, cada
  seção abre estado vazio honesto/somente leitura — sem inventar
  endpoints nem métricas reais.
- **Módulos `moderacao`, `suporte`, `conteudo` e `voz` com UI completa
  pronta para a API**: formulários, listas e prévias; no modo
  demonstração funcionam com dados de exemplo sinalizados e, com
  back-end sem endpoint (`data: null`), a mesma tela abre somente
  leitura com o motivo do servidor e controles desabilitados. Quando o
  Dohko liberar os endpoints por `guild_id`, o front troca o vazio
  pelos dados reais sem refazer a tela.
- **Menu filtrado pelo acesso real do bootstrap**: sem `can_manage` no
  servidor selecionado, só módulos de leitura da conta aparecem;
  módulos `not_implemented` do catálogo ganham selo "em breve";
  Notificações/Insígnias/Coleções ganham selo "NOVO!".
- **Favorito de servidor** (na época desta leva): favoritos sobem para o
  topo da janela de escolha; a persistência aguardava o campo no contrato
  de `PUT /api/frontend/state` — ligado na leva seguinte, abaixo.
- Lógica pura dos painéis em `frontend/src/panels.ts`, com testes em
  `frontend/tests/panels.test.mjs` (compra/saldo, recompensa, ship,
  onboarding, filtro do menu, favoritos).

### Leva de 2026-12-16 (manhã) — favoritos persistidos, acessibilidade e i18n

Branch atualizada com a `develop` (merge `5f6e4b3`), que já traz o
`favorite_guild_ids` do Dohko (PR nº 35 mergeado; CSRF/RBAC confirmados
pelo Paulo no Slack).

- **Favoritos ligados ao endpoint, sem persistência paralela**: a janela
  de escolha lê `favorite_guild_ids` do bootstrap/estado; alternar a
  estrela salva a lista completa em `PUT /api/frontend/state` com
  `X-CSRF-Token` e **recarrega** `GET /api/frontend/state` para validar
  salvar/recarregar, exibindo o que o servidor devolveu (deduplicado, até
  100, só servidores administrados; limpar é enviar `[]`). Erro mantém o
  estado anterior e `401`/`403` seguem somente leitura. No modo
  demonstração sinalizado, favorito é só em memória. Lógica pura em
  `panels.ts` (`normalizeFavoriteGuildIds`/`toggleFavoriteGuildId`) e
  tipos em `api.ts` (`UserPanelState.favorite_guild_ids`,
  `FrontendStateUpdate.favorite_guild_ids`).
- **Acessibilidade e responsivo**: link "Pular para o conteúdo", foco
  visível (`:focus-visible`, inclusive switches), modais com foco inicial,
  prisão de foco (Tab), `Esc` para fechar e retorno do foco ao fechar,
  `aria-label`/`aria-pressed`/`aria-current` em estrela de favorito, tema,
  menus e breadcrumb, rótulos associados aos campos renderizados,
  `scope="col"` nas tabelas, contraste reforçado (botões rosa/verde,
  selo NOVO!, estrela), `prefers-reduced-motion`, topbar/hero/tabelas/
  grades sem overflow no celular e modal com rolagem interna.
- **i18n PT-BR/EN/ES consistente nas telas novas**: novo
  `frontend/src/i18n.ts` (dicionários EN/ES com as mesmas chaves, chave =
  texto PT-BR, interpolação `{nome}`, fallback PT-BR) cobrindo página
  principal, escolha de servidores/favoritos, onboarding da Casa, painéis
  Sonhos/Personalização/Miscelânea, módulos pendentes e menu lateral.
  Trocar o idioma re-renderiza a tela atual (home, modal aberto, módulo
  ou painel aberto) e salva a preferência no servidor quando logado.
- **Tema claro/escuro consistente**: linhas/cards/inputs/selects,
  breadcrumb, preços/métricas e banner da Casa com variantes escuras;
  fundos inline substituídos por classes (`row-soft` etc.).
- **Testes**: `npm test` 16/16 (API 6, incluindo salvar/recarregar
  favoritos com CSRF; painéis 8; i18n 2), typecheck strict e
  smoke estático HTTP 200 (`/`, `dist/app/app.js`, `dist/app/i18n.js`,
  `styles.css`).
- Botão do canto superior por idioma, sempre deixando claro que o login
  é com conta do Discord e só SSO: PT-BR **Entrar com Discord**, EN
  **Login with Discord**, ES **Iniciar sesión con Discord** (texto e
  `aria-label`, alinhado a tema/idioma).
- Pendências: back-end de `moderacao`/`suporte`/`conteudo`/`voz` e das
  seções da conta (núcleo vendável de janeiro); artes finais da mascote;
  validação do Sr. Cléo/Dohko e merge do PR nº 31.

### Leva de 2026-12-16 — autorização Discord, sessão/perfil e subfuncionalidades

Pedido da Rebeca a partir das telas de referência (autorização oficial do
Discord e escolha de servidores):

- **Entrar com Discord = autorização + sessão do portal.** Com back-end,
  o botão navega para `GET /auth/discord/login` (same-origin; URL fora
  do contrato é recusada e cai na rota oficial). O Discord mostra a tela
  oficial — aplicativo, conta conectada, escopos, redirecionamento,
  política/termos, Cancelar/Autorizar — e o callback abre a sessão
  persistente; o front nunca cria sessão de `?code=` nem guarda token.
- **Divergência de escopo documentada:** a referência de terceiros pede
  `identify guilds email`, mas o contrato (`docs/backend-frontend.md`,
  `docs/api.md`) aceita só **`identify guilds`** e recusa `email`/`bot`.
  O front não pede escopo extra sem necessidade: `identify` = usuário/
  avatar; `guilds` = servidores e RBAC por `guild_id`.
- **Demo sinalizado simula a autorização** no mesmo espírito da tela
  oficial (quem pede, conta conectada `voce#0001`, escopos do contrato,
  destino Painel de controle, política/termos, Cancelar/Autorizar), sem
  pedir senha e sem acesso real. Cancelar mantém deslogado; autorizar
  abre a sessão de demonstração e vai à escolha de servidores.
- **Sessão no topo com perfil/permissões:** chip do usuário mostra nome
  e perfil no servidor selecionado; clicar abre a sessão do portal
  (usuário, escopos autorizados, validade da sessão, servidor, perfil
  Dono/Administrador/Gerenciar servidor/Membro e permissões pelos bits
  do Discord cruzados com `can_manage`).
- **Menu × Funcionalidade × Subfuncionalidade:** cada módulo lista suas
  subfuncionalidades (leitura 👁️ / escrita ✏️) no menu lateral e no topo
  da área de trabalho. Leitura acompanha a visibilidade do módulo;
  escrita só com perfil de gestão no `guild_id`, módulo implementado e
  fora de somente leitura (`401`/`403` desabilitam com o motivo). Módulo
  fora do perfil não chama a API e abre somente leitura explicando o
  RBAC. Seções da conta sem endpoint ganham selo "em breve" com back-end.
- **Sair desconecta de verdade e exige a jornada de novo:**
  `POST /auth/logout` com CSRF revoga a sessão no servidor (`401` = já
  sem sessão, limpa localmente); em seguida o front limpa usuário,
  perfil, permissões, CSRF, favoritos, servidor/módulo/subfuncionalidade
  e workspace em memória. Voltar exige Entrar com Discord → autorização
  → sessão → escolha de servidores → janela do cliente. O mesmo
  `clearSession` vale para sessão perdida (`401`).
- Lógica pura testável em `panels.ts` (`loginAction`, `contractScopes`,
  `guildAccess`, `visibleSubfunctions`); testes `npm test` 19/19.

## Painel do servidor (referência de 2026-12-16, identidade própria)

A partir da referência visual enviada pela Rebeca, o painel do servidor
selecionado passou a ter, sem copiar marca/personagem/textos de terceiros:

- **Cabeçalho do servidor** na barra lateral: ícone grande do servidor (ou
  iniciais quando não há ícone), nome, perfil do usuário naquele
  `guild_id`, status da Sophia, botão **Voltar ao Painel de Usuário**
  (retorna à escolha de servidores) e seletor para trocar de servidor.
- **Itens principais**: Visão geral, **Premium para Servidores** (módulo
  `plano`), **Registro de Auditoria** (`registros`), **Parceiros da
  Sophia** e **Baú de Estrelas** (equivalente próprio do loot, ligado às
  Estrelas da Sophia).
- **COMANDOS**: Comandos da Sophia (catálogo detalhado do produto, ver
  abaixo), Comandos por Prefixo, Canais de Comandos e Comandos
  Personalizados.
- **COMUNIDADE**: Mensagens de Entrada/Saída (`engajamento`), Autorole
  (`comunidade` — cargos por reação/botões), Contador de Membros e
  Permissões (`seguranca`).
- **Gestão** (sem duplicar módulos já representados): Moderação, Suporte,
  Conteúdo, Voz e Conta; abaixo, as seções da conta (Sua conta, Estrelas,
  Personalização, Conta e comunidade).
- **Rodapé da barra lateral**: usuário logado (avatar, nome, `@usuário`,
  abre a sessão do portal) e botão **Tema** (claro/escuro).
- **Visão geral à direita** com orientação para usar o menu lateral e
  ilustração da corujinha da Sophia, nos modos real e demonstração.

Integração ao Menu × Funcionalidade × Subfuncionalidade
(`visibleServerNav`/`visibleSubfunctions` em `frontend/src/panels.ts`,
testado): módulo fora do catálogo some; leitura acompanha o perfil;
escrita exige gestão no `guild_id`, módulo implementado e sessão fora de
somente leitura (401/403 desabilitam com o motivo). Parceiros, Baú,
prefixo, canais, comandos personalizados e contador ainda **não têm
endpoint**: no modo demonstração sinalizado interagem só em memória; com
back-end, ficam desabilitados/estado vazio honesto com selo "em breve" —
nenhum endpoint foi inventado. Comandos da Sophia exibe o catálogo do
produto também com back-end, em somente leitura honesto (busca e atalhos
funcionam; toggle desabilitado com o motivo). i18n PT-BR/EN/ES e acessibilidade (botões
reais, `aria-current`, motivos em `title`/selo, foco visível, mobile sem
overflow) cobrem as telas novas.

## Dispositivos e sessões (contrato do PR nº 36)

Tela **Dispositivos e sessões** em Sua conta, ligada ao contrato do
Dohko: bootstrap expõe `sessions` + `auth.sessions_url`; a tela confirma
com `GET /api/frontend/sessions`, destaca a **sessão atual**, mostra
rótulo do dispositivo, último uso e expiração rolante de 7 dias.
Revogar uma sessão (`DELETE /api/frontend/sessions/<id>`, referência
opaca) e encerrar outras/todas (`POST .../revoke-all` com
`keep_current`) exigem **confirmação** na tela e levam CSRF; revogar a
atual limpa a sessão no front e exige nova jornada. `401` é tratado
como sessão expirada (limpa usuário/perfil/permissões/CSRF e volta à
página pública). Revogar não apaga configurações salvas. No modo
demonstração sinalizado, a lista é de exemplo e só muda em memória.

## Premium para Servidores (referência de 2026-12-16)

Tela Premium para Servidores com identidade Sophia: **Nós aceitamos**
Pix, cartão de crédito, cartão de débito e boleto; alternância
**Mensal/Anual (-20%)**; planos **Básico** e **Completo (RECOMENDADO)**;
tabela Recurso × Grátis/Básico/Completo (canais sociais, acompanhamentos
da Twitch, contadores de membros, badge Premium, cargos de Level Up,
comandos personalizados, multiplicador da recompensa diária, drops de
Estrelas e dias sem taxas na lojinha). Página principal atualizada com
os mesmos valores.

**Tabela oficial:** definida pelo Sr. Cléo em 2026-12-16, substituindo
o valor anterior (R$ 29,90/mês ou 12× R$ 25,90): **Básico
R$ 34,99/mês** e **Completo R$ 59,99/mês**, com anual de -20% calculado (Básico R$ 27,99/mês,
R$ 335,90/ano; Completo R$ 47,99/mês, R$ 575,90/ano). Compra é
demonstração sem cobrança; com back-end, assinatura fica "em breve" até
existir checkout — nenhum endpoint de pagamento foi inventado. O
catálogo de planos do back-end (`plano`) ainda pode trazer os valores
antigos e precisa ser atualizado pelo time para não divergir da tela.

## Auditoria, comandos, comunidade, moderação, experiência e Sophia

- **Registro de Auditoria**: eventos reais do módulo `registros`
  (quem/ação/alvo/data/módulo), busca, filtro por módulo, detalhe
  expansível e **exportar CSV** do que está na tela; somente leitura.
- **COMANDOS**: catálogo com busca/categoria e ativar/desativar (demo;
  com back-end, somente leitura até endpoint), prefixo com prévia ao
  vivo, canais permitir/bloquear e comandos personalizados com CRUD e
  limite do plano (Grátis 5, Básico 50, Completo ilimitado).
- **COMUNIDADE**: entrada/saída com canais, variáveis e prévia;
  Autorole com cargos e delay; contador com limite do plano;
  **matriz perfil × funcionalidade** (dono/admin/moderador/membro) em
  Permissões, escrita sempre pelo RBAC do servidor.
- **MODERAÇÃO**: bloqueador de convites, canais armadilha, registro de
  punições, punições/avisos, motivos predefinidos (CRUD demo) e
  registro de eventos; sem endpoint, painéis desabilitados honestos.
- **EXPERIÊNCIA** (mensagens + call unificados): recompensas de XP,
  cargos por nível com limite do plano, bônus/multiplicadores,
  bloqueios de canais/cargos, mensagem ao subir de nível com prévia e
  **resetar XP com confirmação forte** (digitar RESETAR).
- **ALERTAS SOCIAIS** YouTube/Twitch/Bluesky: adicionar conta, destino,
  mensagem com variáveis e prévia, ativar/desativar, limite do plano.
- **SOPHIA no servidor**: eventos com reações, drops (canal/frequência)
  e **Loja de Bugigangas** com itens compráveis em Sonhos (demo).
- **Premium do servidor**: ativar chave com validade (demo 30 dias;
  real aguarda endpoint, só dono), insígnia personalizada com prévia,
  multiplicador daily, drops e dias sem taxas; planos Básico
  R$ 34,99/mês e Completo R$ 59,99/mês.
- **Rodapé do menu**: cartão arredondado com avatar, nome e @usuário à
  esquerda e botão **Tema** à direita; **Sair** fica no menu da conta
  (Sua conta) e encerra a sessão exigindo nova jornada.

Tudo que ainda não tem endpoint interage só no modo demonstração
sinalizado (memória) ou fica desabilitado/estado vazio honesto com
back-end — nenhum endpoint foi inventado.

> Jornadas de UX completas (fluxos, estados, RBAC e critérios de aceite, base para épicos/estórias do Michel): [`ux-jornadas-sophia.md`](ux-jornadas-sophia.md).


## Identidade do usuário logado (2026-12-16)

Avatar, nome de exibição e `@username` vêm sempre do perfil da sessão
Discord (`user` do bootstrap: `display_name`/`global_name`, `username`,
`avatar_url`) em topo, modal/menu da conta, rodapé do menu lateral,
escolha de servidores, Conta e prévia de perfil. Sem `avatar_url`,
mostra iniciais do nome. No modo demonstração sinalizado, uma única
identidade de exemplo consistente ("Você (demonstração)", `@voce#0001`)
em todos os lugares; ao Sair, a sessão em memória é limpa e nenhum dado
do usuário anterior permanece. Botão Tema do rodapé lateral fica à
direita, sem sobrepor nome/`@username` (texto trunca com reticências).

> Especificação de UX de todo o projeto: [`especificacao-ux-sophia.md`](especificacao-ux-sophia.md).

> Mapa das 35 funcionalidades e leva de telas novas: [`mapa-35-funcionalidades.md`](mapa-35-funcionalidades.md).


## Catálogo detalhado de Comandos da Sophia (referências de 2026-12-16)

A tela **Comandos da Sophia** detalha o catálogo do produto com
identidade própria, a partir das referências enviadas pela Rebeca:

- **Introdução:** controle de quais comandos ficam disponíveis no
  servidor e a regra da **Sophia de Bolso** — comando desativado, mas
  disponível no privado, ainda pode ser usado no servidor por quem tem a
  Sophia instalada na conta; sem permissão de aplicativos externos no
  canal, a resposta é efêmera.
- **Atalhos de categoria** ("Sem tempo? Pule diretamente para uma
  categoria!"): Todas, Discord, Moderação, Diversão, Comunidade, Suporte,
  Conteúdo, Experiência, Geral e Menus de contexto, com busca (nome,
  descrição, categoria e sinônimos, sem acento/caixa) e contador de
  resultados.
- **Cards por comando:** slash em destaque, descrição, **sinônimos com o
  prefixo vigente do servidor** (ex.: `s!sophia ping`, `s!ping`), selo
  **Disponível na Sophia de Bolso** quando aplicável, estado
  ativado/desativado neste servidor e **toggle** acessível.
- **Comandos das referências:** `/sophia info|ping|clusters|nerd|apelo|
  convidar`, `/webhook enviar simples|json`, `/webhook repostar`,
  `/webhook editar json`, `/user avatar|banner|info`, `/expressions
  sticker|emoji add|remove`, `/servidor icone|banner|splash|info|cargo
  info|canal info`, `/emoji info`, `/convite info`,
  `/verificarmensagem url|arquivo`, `/notificarmensagem` e os menus de
  contexto Ver avatar/informações/perfil, Ver figurinha da mensagem,
  Salvar Mensagem (Enviar Aqui/na DM) e Transformar Menções em IDs.
- **Categoria Moderação** (referências de 2026-12-16): `/baninfo`,
  `/painel` (link de configuração, selo Sophia de Bolso), `/limpar`
  (1 a 1.000 mensagens), `/modlog`, `/ban`, `/kick`, `/warn`, `/mute`,
  `/unban`, `/unmute`, `/unwarn`, `/warnlist` e `/lock`, cada um com
  descrição, sinônimos pelo prefixo do servidor e toggle por
  `guild_id` no mesmo RBAC do catálogo (demo em memória; real somente
  leitura até endpoint, 401/403 com motivo). Os antigos `/silenciar` e
  `/aviso` viraram sinônimos de `/mute` e `/warn`. Além disso, o
  catálogo já existente (cargo, ticket, boas-vindas, anúncio, nível,
  ranking, ajuda).
- **Categoria Diversão** (referências de 2026-12-16): `/evento entrar`,
  `/evento stats`, `/evento inventario`, `/evento rank`, `/evento sair`,
  `/evento boost`, `/dancadascadeiras`, `/ship`, `/rolar`,
  `/girarmoeda`, `/oraculo`, `/cancelar`, `/jogosvorazes`, `/invocar`,
  `/jankenpon`, `/avaliar waifu`, `/avaliar husbando`,
  `/texto maiusculo`, `/texto minusculo`, `/texto zombar` e
  `/texto qualidade`, com descrições, sinônimos pelo prefixo, selo
  Sophia de Bolso nos comandos pessoais e toggle por `guild_id` no
  mesmo RBAC do catálogo.
- **RBAC por `guild_id`:** o toggle é por servidor (desativar num
  `guild_id` não afeta outro). No modo demonstração sinalizado, muda só
  em memória; com back-end, escrita exige gestão no `guild_id` e sessão
  fora de somente leitura (401/403 desabilitam com o motivo) e, mesmo
  assim, **aguarda endpoint** — nenhum endpoint foi inventado.
- Lógica pura testável em `panels.ts` (`COMMAND_CATALOG`,
  `COMMAND_CATEGORIES`, `filterCommands`, `groupCommandsByCategory`,
  `commandSynonymsWithPrefix`, `commandToggleKey`,
  `commandToggleAccess`); i18n PT-BR/EN/ES e acessibilidade (atalhos e
  toggle são botões/checkbox reais com rótulo, foco visível, contagem em
  `role="status"`, mobile sem overflow).

## Mensagens de Entrada/Saída + Editor de Mensagem (referências de 2026-12-16)

A tela **Mensagens de Entrada/Saída** (menu Comunidade do servidor,
módulo `engajamento`/subfunção `boas-vindas`) segue as referências da
Rebeca, com identidade e textos próprios da Sophia:

- **Entrada:** ativar/desativar, canal onde as mensagens serão enviadas,
  segundos para deletar a mensagem (0 = nunca deletar, validado
  0–604800) e prévia da mensagem com botão **Editar**.
- **Saída:** ativar/desativar, canal de saída e prévia editável da
  despedida. **DM:** ativar as mensagens diretas ao usuário quando
  alguém entrar, com prévia editável própria.
- **Editor de Mensagem** (modal acessível, foco preso, Esc fecha):
  Template de Mensagens (8 templates; aplicar pede confirmação
  "Você realmente quer substituir?"), Importar (embed em JSON de outro
  bot: mensagem completa, `{embed:{…}}` ou embed puro, cor numérica ou
  `#RRGGBB`), Alterar modo de edição (visual/JSON), Testar Mensagem
  (valida e confirma sem postar), Visualização na
  Vertical/Horizontal, Formatar JSON, Modo Básico e Modo Components V2
  (Avançado), conteúdo com inserir Canais/Cargos/Emojis, prévia ao
  vivo com placeholders resolvidos e tabela "Quais
  variáveis/placeholders eu posso usar?" (`{@user}`, `{user.name}`,
  `{user.avatar}`, `{user.id}`, `{user.discriminator}`, `{user.tag}`,
  `{guild.name}`, `{guild.size}`, `{guild.icon}` e atalhos
  `{usuario}`/`{membro}`/`{servidor}`/`{total}`).
- **Embeds:** adicionar/remover, cor (seletor + paleta), autor
  (nome/URL/ícone), título/URL, descrição, fields (adicionar/remover,
  inline), imagem, thumbnail, rodapé (texto/ícone); **linhas de
  botões** até 5×5 (rótulo/URL/emoji). Validação: conteúdo ≤ 2.000,
  ≤ 10 embeds, ≤ 25 fields, URLs http(s), mensagem não vazia.
- **RBAC por `guild_id`:** escrita exige gestão no servidor e sessão
  fora de somente leitura (401/403 com motivo). Demo sinalizado guarda
  tudo em memória, por servidor. Com back-end, persistem pelo contrato
  existente (`PUT /api/guilds/<guild_id>/config` com CSRF) canal,
  ligar/desligar, título, descrição/conteúdo, cor e imagem de
  entrada/saída, com canais reais de `GET .../channels`; deletar após,
  DM, templates/importar, fields, botões e Components V2 ficam
  somente leitura honesto aguardando endpoint — nenhum endpoint
  inventado.
- Lógica pura testável em `panels.ts` (`defaultJoinLeaveConfig`,
  `MESSAGE_TEMPLATES`, `MESSAGE_PLACEHOLDERS`, `renderPlaceholders`,
  `validateJoinLeaveMessage`, `messageToJson`/`messageFromJson`,
  `formatMessageJson`, `validDeleteAfterSeconds`, `joinLeaveAccess`);
  i18n PT-BR/EN/ES, tema claro/escuro e mobile sem overflow.

## Comando `/embed` / `!embed` — especificação do front e requisito de back-end (2026-12-16)

Verificação no servidor da MAB GEEK: o bot **Sophia — Assistente Mab
Geek** atual só responde `!ping`, `!status`, `!help`, botões de cargos e
menção. `!embed` não responde e o slash `/embed` só aparece de outros
bots — **hoje o bot não tem comando de embed**, por isso a embed de
boas-vindas pedida para o canal de testes não pôde ser postada por ele.

O front (PR nº 31) documenta/implementa a especificação:

- Catálogo Comandos da Sophia: card `/embed` (Conteúdo), sinônimos pelo
  prefixo do servidor (`!embed` com prefixo `!`), toggle por `guild_id`.
- Tela Comandos da Sophia: cartão do comando com permissão de quem
  invoca (**Gerenciar mensagens**), parâmetros e **prévia** da embed de
  boas-vindas (título, descrição, campo “Primeiros passos”, imagem,
  rodapé e cor roxa Sophia), reaproveitando o Editor de Mensagem.
- Parâmetros: `canal`, `conteudo`, `titulo`, `descricao`,
  `campo_nome`/`campo_valor`/`campo_inline` (até 25 campos), `imagem`,
  `thumbnail`, `rodape` e `cor` (`#RRGGBB`); placeholders
  `{@user}`/`{user.*}`/`{guild.*}` e validação/limites do editor.
- Payload: o JSON do Editor de Mensagem (`content` + `embeds[]`).

**Requisito de back-end (Dohko/Michel):** implementar no bot o slash
`/embed` e o sinônimo por prefixo (`!embed`), com RBAC (Gerenciar
mensagens), postagem no canal alvo e os parâmetros acima. Sem isso, a
embed só existe como prévia no painel — nenhum endpoint/comando é
inventado no front. Alternativa até lá: autorizar outro bot de embed.

## Comandos utilizáveis e cargos por reação — correção (2026-12-16)

Reclamação: pelo Painel de controle não dava para usar os comandos nem
fazer cargos por reação. Diagnóstico no front: no modo real o toggle
por comando ficava sempre desabilitado (aguardando endpoint) sem teste
nem liga/desliga utilizável, e o selo dizia “ativado” sem estado real;
cargos por reação no demo só ligava/desligava cargos prontos e no real
só criava painel de um par, sem editar, prévia ou simulação.

Correção no PR nº 31:

- **Comandos:** prefixo e `commands_enabled` vêm da configuração real
  do servidor (`guild_id`); liga/desliga geral persiste via
  `PUT /api/guilds/<guild_id>/config` com CSRF e RBAC de gestão
  (401/403 = somente leitura). Simulador **Testar um comando** e botão
  **Testar comando** em cada card resolvem slash/sinônimo/prefixo,
  respeitam toggle geral e por comando (demo) e respondem honestamente:
  `ping`/`status`/`help` já existem no bot; os demais estão catalogados
  aguardando implementação — nada é postado no Discord. Toggle por
  comando no real segue desabilitado com o motivo (aguarda endpoint) e
  o selo não finge estado; no demo o toggle re-renderiza o card.
- **Cargos por reação:** formulário com título, descrição, canal,
  modo e **pares emoji → cargo dinâmicos** (adicionar/remover, rótulo,
  validação de duplicados e limite de 20), prévia ao vivo e simulação
  clicável como membro (modo `unique`: pegar um cargo remove os outros
  do painel; clicar de novo remove). Demo: CRUD completo em memória
  (criar/editar/excluir/publicar). Real: criar (`POST
  .../reaction-roles`), editar (`PUT .../reaction-roles/<id>`) e
  publicar (`POST .../publish`) com canais/cargos reais e RBAC;
  **excluir painel real aguarda endpoint** e fica desabilitado com o
  motivo — nenhuma rota inventada.

**Requisitos de back-end (Dohko/Michel):** endpoint de toggle por
comando por `guild_id` (estado + escrita com CSRF/RBAC), implementação
dos comandos catalogados no bot (hoje só `!ping`/`!status`/`!help`,
cargos e menção) e `DELETE .../reaction-roles/<id>` para excluir
painel real. Testes 35/35, typecheck limpo, smoke HTTP 200.

## Contrato PR nº 39 ligado ao front (2026-12-16)

- **Embed entregue:** `/embed` e sinônimo por prefixo publicam embed
  único (gerenciar mensagens/servidor; DM recusada). Card/prévia
  atualizados; parâmetros slash `titulo`, `descricao`, `cor`, `imagem`,
  `rodape`, `imagem_rodape` e campo `Nome=Valor` no prefixo. Falta
  teste real no Discord após deploy/sync.
- **Toggle por comando:** tela Comandos da Sophia carrega
  `GET /api/guilds/<guild_id>/commands` e mostra o catálogo real
  (`ping`/`status`/`help`/`embed`) com `enabled` do servidor; toggle
  grava `PUT .../commands {command, enabled}` com CSRF/RBAC e usa o
  payload devolvido — **sem estado local como verdade**. Cards do
  catálogo amplo seguem planejados e sem toggle no modo real.
  Simulador respeita `disabled_commands` do servidor.
- **Anti-spam de menção:** Canais de Comandos (real) escolhe
  `mention_channel_id` entre canais reais e `mention_reply_enabled`,
  salvando via `PUT .../config`; sem canal = silêncio a menções.
- **Cargos por reação:** excluir painel real via
  `DELETE .../reaction-roles/<id>` com confirmação e RBAC, além de
  criar/editar/publicar já ligados.

## Identidade visual no deploy (2026-12-16)

Após divergência visual no gateway AWS (emoji de coruja genérico e título amarelo-limão), as artes aprovadas do protótipo foram versionadas em `frontend/assets/` (`sophia-identidade.svg`, `sophia-pagina-principal.svg`, `sophia-painel-cargos.svg`, invólucros SVG com WebP incorporado, pois o push do conector aceita UTF-8). Marca e hero usam `sophia-identidade.svg`; título do hero em degradê rosa `#FF42AA` → roxo `#8B32FF` → ciano `#00D9FF`. Premium mantido: Básico R$ 34,99/mês e Completo R$ 59,99/mês. Deploy deve servir `frontend/assets/` junto de `index.html`/`styles.css`/`dist/`.

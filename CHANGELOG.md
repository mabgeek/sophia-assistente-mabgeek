# Changelog — Sophia — Assistente Mab Geek
- Front-end 0.8.30 (PATCH): header compacto até 1600px (gaps/fonte/paddings menores, `min-width:0` nos links) para o botão “Iniciar sesión con Discord” não cortar na borda direita a 1536px em ES; ordem do menu e identidade inalteradas; teste de regressão do breakpoint.
- Front-end 0.8.29 (PATCH): menu do topo na ordem da referência — Suporte, Comandos, Daily, Premium, Wiki, Equipe, Fan Arts, Patrocinadores e Lojinha de Sonhos — com ícones, barra azul/violeta e âncoras para seções próprias da Sophia; i18n PT-BR/EN/ES.
- Front-end 0.8.28 (PATCH): label do CTA final alterado para “Me adiciona hihi!” a pedido da Rebeca, com i18n EN (“Add me, hehe!”) e ES (“¡Añádeme, jiji!”); o clique continua abrindo o convite oficial da Sophia Bot com Administrator.
- Front-end 0.8.27 (PATCH): menu do topo reforçado igual ao protótipo (itens em maiúsculas, espaçamento de 30px, sem sublinhado de link) e CSS/JS versionados na index + no-cache para HTML/CSS/JS, para o navegador não servir o styles.css antigo com o HTML novo no DEV.
- Front-end 0.8.26 (PATCH): menu do topo igual ao protótipo (marca à esquerda, âncoras centrais Início/Funcionalidades/Comandos/Premium para as seções da página e ações à direita, sem reintroduzir itens removidos); Tema claro/escuro e idioma PT-BR/EN/ES persistem ao recarregar também deslogado via cookie first-party de apresentação (logado sincroniza com o estado do servidor); cobertura i18n de todas as chaves das telas em EN/ES; Entrar com Discord segue SSO identify/guilds → escolha de servidores, com falha voltando à index com aviso amigável.
- Front-end 0.8.25 (PATCH): retorno de falha do callback OAuth (/?auth_error=cancelled|missing_code|...) mostra aviso amigável no front e limpa o parâmetro da URL, sem JSON cru; teste de regressão do auth_error.
- Front-end/back-end 0.8.24 (PATCH): convite da Sophia Bot com permissões completas — “PERMITIR TUDO” autorizado pela Rebeca em 2026-12-18. O authorize oficial do Discord passa a pedir Administrator (permissions=8, concede todas as permissões) nos escopos bot + applications.commands; o front só abre convite com esse bit (fail-closed contra convite parcial) e o back-end gera invite_url já completo. Login SSO continua só identify/guilds.
- Front-end 0.8.23 (PATCH): CTA final “Bora deixar o servidor incrível?” agora convida a Sophia Bot — botão “Adicionar a Sophia ao meu servidor” abre o authorize oficial do Discord (escopos bot + applications.commands, permissões mínimas, sem Administrator) para o usuário escolher o servidor dele, sem exigir login no portal; back-end expõe invite_url público fail-closed no bootstrap 401/auth e o front valida a URL antes de abrir. Login SSO continua só identify/guilds.
- Front-end 0.8.22 (PATCH): mesma Sophia das artes de Notícias/Moderação em todas as seções — cabelo longo roxo escuro com mechas magenta/ciano, óculos redondos, presilha de estrela e moletom violeta com estrela branca; Diversão/XP/Alertas/Customização refeitas mantendo contexto e Comunidade refeita em quadro completo ilustrado (amigas, bolo, calendário de eventos, jornal e sugestões), sem board cortado.
- Front-end 0.8.21 (PATCH): artes das seções refeitas no estilo da Sophia do megafone — mesma personagem, poses e objetos únicos por contexto (Diversão dados/coração/enquete/sorteio; XP degraus de estrelas/troféu/medalhas; Alertas sino/vídeo/live; Customização painéis/cores/pincel; Comunidade festa com amigos/bolo/calendário), sem repetir Notícias/Identidade.
- Front-end 0.8.20 (PATCH): artes originais próprias para Diversão, XP, Alertas e Customização; Comunidade com arte própria, sem repetir imagens entre seções.


- Front-end 0.8.18 (PATCH): chip “Painel de controle” da seção de customização abre o Painel de controle (SSO do Discord se deslogado → escolha de servidor) em vez de buscar o termo nos comandos e cair em resultado vazio; rodapé público sem texto interno de proposta, com o slogan da Sophia.

- Front-end 0.8.17 (PATCH): novas seções originais de funcionalidades (diversão, XP/cargos, alertas de criadores, customização e comunidade) na identidade da Sophia, com chips clicáveis e i18n PT/EN/ES; seção Identidade visual e item de menu removidos da página pública.
- Front-end 0.8.16 (PATCH): auditoria de todos os botões; chips do hero/features, cards de comandos, cores da paleta e meios de pagamento viraram controles funcionais; regressão impede botão sem handler.

Todas as mudanças relevantes deste projeto são registradas aqui, seguindo
[Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e
[Versionamento Semântico](https://semver.org/lang/pt-BR/) (MAJOR.MINOR.PATCH).

## [Não lançado]

### Corrigido

- Deploy/pipelines (PR nº 97): scripts `deploy/pipelines/deploy-environment.sh`, `smoke-test.sh` e `switch-production.sh` versionados como executáveis (`100755`, mode-only, sem mudança de conteúdo), para clone novo não quebrar com `Permission denied` nem depender de `chmod` via SSM/MFA.
- Documentação de deploy (PR nº 71): `deploy/pipelines/Caddyfile.example` documenta o gateway por portas (DEV `:8082` → painel `8101`, homologação `:8081/:80` → `8102`, teste `:8080` → `8103`) em blocos comentados, sem mudança de comportamento; ressalva: exemplo de `DISCORD_REDIRECT_URI` HTTP `:8082` desatualizado frente ao redirect HTTPS via nip.io do DEV.

- Front-end 0.8.15 (PATCH): hero quebrado no DEV corrigido — a regra antiga `.hero{display:grid;grid-template-columns:1.15fr .85fr;padding:56px 6vw}` nunca era resetada, então a section virava grid de 2 colunas (conteúdo espremido em ~190px, título Pacifico cortado e onda como barra grossa na coluna ao lado); reset completo (`display:block;padding:0`), onda sobreposta à base (`margin-top:-56px`, fill conforme tema), título sem margem negativa, chips na escala da coluna, tema consistente (tipo-ex/plan-card/cmd-code/tcard nos dois modos) e paleta com nome/hex em spans próprios sempre legíveis. Removidas da página pública as seções internas “As telas e o fluxo do usuário” e “Cards sugeridos para o Trello” e os itens de menu correspondentes (Telas & fluxo / Cards do Trello), a pedido da Rebeca.

- SSO Discord (back-end): login e callback no mesmo host — `DISCORD_REDIRECT_URIS` (allowlist de hosts alternativos do ambiente, cadastrados no Developer Portal), redirect escolhido pelo host da requisição e usado também na troca do `code`, cookies `Secure` conforme o esquema do host usado e login em host fora da allowlist recomeçando no host canônico sem gravar cookie. Corrige o "State inválido no callback (possível CSRF)" do DEV ao logar pelo nip.io HTTPS com redirect apontando para o gateway ELB HTTP (cookie de state host-only não atravessa hosts).

- Front-end 0.8.14 (PATCH): divergências do DEV corrigidas — selo do hero sem esticar (regra antiga `.b2{top:16%}` somava com `bottom` e alongava o selo), `[hidden]` global para o painel não vazar na página pública (`#panelView{display:grid}` sobrescrevia o `hidden`), paleta de cores em coluna sem cortar nome/hex, demo só com `?demo=1` explícito (sem back-end vira público somente leitura, sem oferta de demo no login indisponível), resíduos EN/ES dos toasts/erros traduzidos e tema/idioma persistindo pelo contrato (`PUT /api/frontend/state` com sessão+CSRF; público não persiste, sem localStorage).

- Front-end 0.8.13 (PATCH): botões quebrados corrigidos — Salvar alterações e toggles da Visão geral ligados à API por guild_id (welcome_enabled/reaction_roles_enabled; módulos sem endpoint desabilitados honestos), Registro de Auditoria real com busca/filtro/exportar ligados, switches de módulos pendentes desabilitados e teste de regressão `buttons.test.mjs` auditando todo controle `data-*` sem handler.

- Front-end 0.8.12 (PATCH): escala do index.html igual ao protótipo aprovado (topo/hero 1240px, seções/CTA 1120px, arte do hero rente à base sem borda inferior, nome Sophia clamp 118px, comandos compactos 240px), revertendo a ampliação 1520/1680px que divergia da referência. Testes 49/49.

- Front-end 0.8.11 (PATCH): topo fiel ao protótipo (container 1024px/66px, sem pill no INÍCIO, PT-BR com chevron, Tema com sol em SVG branco, Sair oculto deslogado via `[hidden]`) e botões do topo ligados primeiro (menu/idioma/tema/Entrar), com timeout de 8s na API para o bootstrap não travar o login. Testes 49/49.

- Front-end 0.8.10 (PATCH): teste do asset do hero corrigido para os bytes exatos das artes (hero 593656, notícias 480889, moderação 407495) e card do hero no formato vertical do protótipo (23/38, arte 1120×2240 ancorada no topo), sem o quadro quadrado que encolhia a mascote; notícias/moderação seguem `object-fit:contain` sem corte.

- Front-end 0.8.9 (PATCH): página principal inteira traduzida PT-BR/EN/ES (toda chave `data-i18n*` do `index.html` e cards dinâmicos de comandos nos dicionários EN/ES), tema padrão escuro do protótipo com toggle claro visível na página inteira (home, cards, onda, painel, modal e formulários), hero desktop com Convidar/Saiba mais/Painel e chips na mesma linha (wrap só ≤1023px) e comandos na escala do protótipo (container 1680px, busca e cards grandes). Sem métricas fictícias no hero.

- Front-end 0.8.8 (PATCH): fundo escuro fiel aos prints em todas as seções da página principal (padrão, sem depender do tema), comandos visíveis em cards escuros e artes exatas em quadro quadrado `object-fit:contain`.


### Adicionado

- Documentação de acesso ao banco por perfil (`docs/database-access-by-role.md` + Wiki `Acesso-ao-banco-por-perfil`): matriz QA, arquitetos, Tech Leader (TL), sustentação e DBA por ambiente (dev/tst/hml/produção), aprovação, emergência, revisão/revogação e fluxo em que a infraestrutura provê o acesso aprovado — sem credenciais no Git/Wiki.
- Front-end 0.8.7 (PATCH): página principal fiel ao protótipo aprovado, seção a seção — topo violeta (menu maiúsculo 12,5px, ações 44px), hero índigo com rabiscos/onda/badges, seções claras `#fbfaff` (bloco 1120px, títulos Baloo 2 violeta), Notícias/Moderação, Comandos, Identidade, Premium, Fluxo, Trello, CTA e footer nas medidas/cores/fontes do protótipo (desktop e mobile, menu hambúrguer ≤900px). Artes exatas do protótipo (hero 1120×2240, notícias/moderação 1600×1600, bytes originais) em quadro quadrado com `object-fit:contain`, sem crop/faixa cortada. Testes 44/44.

- Front-end 0.8.4 (PATCH): login Discord fail-closed sem `auth.configured` do back-end; modal amigável + demonstração sinalizada em vez de redirect com `client_id` placeholder ("Formato de formulário inválido").
- Hero 0.8.3 igual à referência aprovada e demo sinalizada no DEV (`?demo=1`) (PR nº 55).
- Front-end 0.8.1 (PATCH): tela do cliente sem dados internos; rodapé público enxuto `Sophia v0.8.1 · build sophia-assistente-alpha-build-0.8.1` (código injetado pela pipeline na meta `sophia-build`). Breadcrumb, patch notes e detalhes de pipeline ficam só nos documentos internos. Banner de demonstração removido da tela do cliente, com teste de regressão `frontend/tests/client-screen.test.mjs`.

### Adicionado
- DAS v2.3 (`docs/architecture.md` §1.1): as 3 peças da Sophia definidas
  pelo Sr. Cléo — client/bot Discord, server/SaaS e portal e-commerce —
  com mapa mental, diagramas UML (componentes, classes, sequência) e
  status honesto por peça; bot fora da máquina local, tudo na AWS.
- `docs/patch-notes-dev.md` (pedido do Sr. Cléo em 2026-12-16):
  patch notes DEV da baseline `develop` até o PR nº 49 (commit
  `5b2fab1`), consolidando front/UX (Rebeca), back-end/bot (Dohko) e
  infra/ambientes (Paulo), com limitações conhecidas e critérios de
  aceite da baseline DEV. Ligado em `docs/README.md`.
- `docs/referencia-oficial-telas.md`: conferência do PR nº 47 contra a
  versão acumulativa das telas (referência oficial), divergências
  registradas e critério de pronto de tst/hml.
- Tabela oficial de preços registrada (Sr. Cléo, 2026-12-16): Premium
  Básico R$ 34,99/mês e Completo R$ 59,99/mês; especificação técnica,
  DAS, wiki e documentos de UX/front alinhados.
- Identidade visual aprovada no front (PR nº 47): artes da Sophia
  versionadas em `frontend/assets/` (`sophia-identidade.svg`,
  `sophia-pagina-principal.svg`, `sophia-painel-cargos.svg`), marca e
  hero usando `sophia-identidade.svg`, título do hero em degradê
  rosa/roxo/ciano e hero claro; teste `frontend/tests/identity.test.mjs`
  (38/38). Deploy deve servir `frontend/assets/` junto de
  `index.html`/`styles.css`/`dist/`. Preços Premium exibidos
  (R$ 34,99/R$ 59,99) são a tabela oficial definida pelo Sr. Cléo
  em 2026-12-16, substituindo R$ 29,90/mês ou 12× R$ 25,90.
- DAS v2.2 (`docs/architecture.md` §5.5, pedido do Paulo em
  2026-12-16): desenho do gateway AWS entre client e server (TLS,
  roteamento, rate limit, validação barata, sem regra de negócio na
  borda), gerenciador único de token rolante com expiração de 7 dias e
  revogação auditada, token por OS e por campanha (7 dias, revogável),
  revogação do painel por inadimplência do plano mensal via webhook
  assinado/idempotente e persistência comercial confiável (cliente, ID
  Discord, ordem de compra, OS, campanha, assinatura, confirmação de
  pagamento, token só como hash, auditoria). Status honesto: desenho/
  plano sem implementação — sessão rolante (PR nº 33/36) mergeada e
  modelo empresa/token preparado local; ADR-12/13 registradas e
  especificação técnica alinhada (§3.5, planos e rastreabilidade).
  Regras de negócio a conferir com o Michel. Somente documentação.
- Gate de produção registrado (decisão do Sr. Cléo, 2026-12-16): ir
  para PRD exige aprovação de Michel Piroutek (arquiteto de negócios)
  e do Sr. Cléo (arquiteto de soluções), além do GMUD aprovado.
  Registrado em `docs/ambientes-urls.md`, nos dois GMUDs
  (`docs/gmud/`), em `docs/pipelines.md` e na wiki. Nenhum gate foi
  ativado ou alterado.
- Documento de ambientes e URLs (`docs/ambientes-urls.md`, pedido do
  Sr. Cléo em 2026-12-16): fonte única das URLs dev/tst/hml/produção
  blue/green com front/back separados (PR nº 41), responsáveis
  (Rebeca front, Dohko back, Paulo produção/bootstrap) e estado
  honesto — homologação sem URL no ar (URL nativa a publicar pelo
  Paulo após o bootstrap; `dash-hml.sophia.com.br` planejado), tst
  preparado/manual, produção desligada até GMUD aprovado
  (`dash.sophia.com.br` planejado). Ligado em `docs/README.md` e na
  wiki (`docs/wiki/Ambientes-e-URLs.md`, Home e sidebar).
- Pipelines separadas front-end (Rebeca) x back-end (Dohko) para
  dev/tst/hml (decisão do Sr. Cléo, 2026-12-16): CI próprios
  (`ci-frontend.yml`, `ci-backend.yml`) e deploys próprios por
  componente/ambiente (`deploy-frontend-{development,test,homologation}.yml`,
  `deploy-backend-{development,test,homologation}.yml`, em
  `deploy/github-actions-*.yml`), com gatilhos por caminho
  (`frontend/**` x `src/**` etc.), GitHub Environments próprios e
  trava de concorrência por ambiente. tst preparado com disparo só
  manual (sem QAs, promoção dev -> hml direta); produção blue/green
  segue geral com o Paulo, gate `SOPHIA_DEPLOY_ENABLED` desligado e
  GMUD aprovado como pré-requisito. Esteiras gerais de dev/hml do
  PR nº 37 substituídas; `deploy-environment.sh` aceita os ambientes
  separados (front estático sem bot/banco, portas 8101-8103/8111-8113).
  Documentação em `docs/pipelines.md` + wiki; testes em
  `tests/test_pipelines.py`.
- Comando de embed do bot: `!embed` (segmentos `Título | Descrição |
  cor: #RRGGBB | imagem: URL | rodapé: texto | campo: Nome=Valor`) e
  slash `/embed` publicam embed único no canal, só para quem pode
  gerenciar mensagens/servidor (erro claro sem permissão; DM recusada).
  Domínio puro em `bot/embed_command.py`, testes em
  `tests/test_embed_command.py`.
- Anti-spam de menção (Sr. Cléo): em servidor, a Sophia só responde a
  menção no canal `mention_channel_id` da config do servidor (editável
  via `PUT /api/guilds/<id>/config`); padrão sem canal = silêncio.
  Ajuda completa só no canal de comandos, cooldown de 30s por canal
  em `!help`/`/help` (slash novo).
- Toggle de comandos por servidor: catálogo real (`bot/commands.py`:
  ping/status/help/embed), `GET|PUT /api/guilds/<id>/commands`
  (sessão+CSRF+RBAC por `guild_id`), `disabled_commands` persistido na
  config do servidor e respeitado pelo bot na execução (prefixo e
  slash). Contrato em `docs/backend-frontend.md`, `docs/api.md` e
  OpenAPI; auditoria `guild.commands_updated`.
- Especificação técnica de todas as funcionalidades em
  `docs/especificacao-tecnica.md` (v1, 2026-12-16, para revisão do
  Michel e do Sr. Cléo): jornadas/módulos com objetivo, atores/RBAC,
  fluxos, regras, entradas/saídas, dados por `guild_id`, erros,
  segurança, critérios de aceite e status honesto (mergeado, PR aberto
  nº 31, preparado local sem push, planejado, fora de escopo), matriz
  de rastreabilidade, decisões, perguntas abertas com dono e glossário.
  Página-resumo na wiki (`docs/wiki/Especificacao-tecnica.md`) ligada
  na Home/sidebar e no índice `docs/README.md`. Somente documentação.
- Pipelines/esteiras por ambiente (desenvolvimento, teste,
  homologação e produção **blue/green**): workflows
  `deploy-development.yml`, `deploy-homologation.yml`,
  `deploy-production.yml` e `rollback-production.yml` versionados em
  `deploy/github-actions-*.yml` (admin copia para
  `.github/workflows/` na ativação; integração sem permissão de
  workflows), scripts em `deploy/pipelines/`
  (deploy por ambiente, troca de cor no Caddy com restauração em
  falha, smoke test, override de Compose com portas/volumes por
  ambiente) e testes em `tests/test_pipelines.py`. Deploy real
  nasce **desligado** pelo gate `SOPHIA_DEPLOY_ENABLED`, via OIDC +
  SSM sem chave longa/SSH, aprovação no Environment `production`
  para a troca de tráfego e trava de concorrência. Documentação em
  `docs/pipelines.md` + wiki `Pipelines-e-ambientes`; ativação
  depende de AWS/IAM/OIDC/domínio e de **GMUD aprovado**
  (`docs/gmud/gmud-esteiras-sophia.md`, entregue pelo Paulo e
  aguardando aprovação de Sr. Cléo, Nones e TL).
- Gerenciamento de sessões do usuário: `GET /api/frontend/sessions`
  (dispositivos/sessões ativas), `DELETE /api/frontend/sessions/<id>`
  (revoga uma) e `POST /api/frontend/sessions/revoke-all` (encerra todas,
  `keep_current` opcional), com CSRF, só sessões próprias, expiração
  rolante de 7 dias, auditoria e contrato completo no bootstrap
  (bootstrap/estado/sessões, sem estado paralelo no cliente). Time com
  `users.manage`: `/api/admin/sessions` para revogar sessões de um usuário.
  Metadados de dispositivo (rótulo/user-agent) e IP só em hash.
- Back-end real dos módulos **Moderação, Suporte, Conteúdo e Voz** por
  `guild_id` (núcleo vendável do MVP de janeiro), no contrato existente
  (`GET /api/guilds/<id>/modules/<modulo>`, `demo: false`, RBAC do painel
  e CSRF nas escritas): configuração persistida por servidor
  (`PUT .../modules/<modulo>/config`, validação estrita por módulo,
  padrão desligado) no mesmo backend JSON/MongoDB/relacional
  (`guild_module_configs`, `support_tickets`, `announcements`,
  `moderation_cases`, com coleções/validadores em `deploy/mongodb/`).
  Moderação com automod básico no bot (palavra bloqueada, convite de
  outro servidor, links, spam de menções; apagar/advertir + caso
  registrado) e ação manual `warn`/`note`/`timeout`/`kick`/`ban`
  (timeout/kick/ban executados pelo bot antes de registrar; convite
  passa a pedir Expulsar/Banir/Moderar membros, sem Administrator).
  Suporte com fila de tickets (categorias/prioridade/status/responsável).
  Conteúdo com anúncios em rascunho/agendado persistido, aprovação
  opcional e publicação manual como embed única da Sophia. Voz como
  configuração persistida de canais temporários
  (`capabilities.temporary_channels: "config_only"`; criação automática
  e executor de agendamento são a etapa seguinte, declarados no
  contrato sem dado fictício). Testes em `tests/test_guild_modules.py`;
  contrato em `docs/backend-frontend.md`/`docs/api.md`/
  `docs/openapi.yaml` e DAS §5.2.
### Adicionado
- Servidores favoritos no estado do usuário: `favorite_guild_ids` em
  `GET|PUT /api/frontend/state`, persistido por usuário no servidor
  (`panel_states`, até 100, deduplicado, só servidores administrados;
  limpar com `[]`), sem persistência local paralela. Contrato em
  `docs/backend-frontend.md`/`docs/openapi.yaml`.
- Documento de **patch notes** em `docs/patch-notes.md`: histórico por
  versão/data em linguagem de equipe/cliente (entregas até o PR nº 33) e
  processo obrigatório de preencher a cada nova atualização/merge, na mesma
  entrega, junto do CHANGELOG — registrado também em
  `docs/contributing.md`, `docs/development-standard.md` (§5.4) e no índice
  de documentação. Publicação: comando `publish-patch-notes` posta a
  entrada mais recente como embed única da Sophia no canal de atualizações
  (`SOPHIA_UPDATES_CHANNEL_ID` só por ambiente; `--dry-run` sem segredo),
  com testes em `tests/test_patch_notes.py`.
- Autenticação SSO Discord (`identify`+`guilds`, nunca `bot`) com sessão
  **persistente no servidor** e validade **rolante de 7 dias**: reiniciar
  o painel não desloga, access token renova via refresh token guardado
  criptografado, expiração/logout revogam só a sessão sem apagar
  configurações. Breadcrumb gerado pelo back-end
  (`Início > Painel de controle > servidor > módulo`) e estado/preferências
  por usuário (servidor/módulo/tema/idioma) persistidos no servidor e
  restaurados ao voltar (`GET|PUT /api/frontend/state`). Regra do Dohko:
  dado não salvo é perdido ao perder a sessão, sem rascunho local
  recuperável. Especificação no DAS §5.2; contrato em
  `docs/backend-frontend.md`/`docs/api.md`/`docs/openapi.yaml`.
- Front ligado ao contrato do PR nº 39 (PR nº 31): catálogo real de
  comandos com `enabled` do servidor via `GET|PUT
  /api/guilds/<guild_id>/commands` (sem toggle local como verdade),
  `/embed` entregue, `mention_channel_id` anti-spam editável em Canais
  de Comandos e exclusão de painel de cargos por reação via DELETE.
  Testes 37/37.
- Página principal sem métricas fictícias (PR nº 31): removido o bloco
  `.hero-stats` ("12.500+ servidores", "3,6M+ mensagens/mês", "99,9%
  uptime") e seus estilos/traduções, conforme re-revisão do Dohko —
  número público só com fonte real da API.
- Comandos utilizáveis e cargos por reação no painel (PR nº 31):
  liga/desliga geral real de comandos (`commands_enabled` via config
  do servidor, CSRF/RBAC por `guild_id`), simulador de teste de
  comando (slash/sinônimo/prefixo, honesto sobre o que o bot já
  executa) e CRUD de painéis de cargos por reação com pares
  emoji → cargo dinâmicos, prévia e simulação `unique` (demo completo;
  real cria/edita/publica pela API existente). **Requisitos de
  back-end:** toggle por comando, comandos catalogados no bot e
  `DELETE` de painel. Testes 35/35.
- Comando `/embed`/`!embed` especificado no front (PR nº 31): card no
  catálogo (Conteúdo, sinônimo pelo prefixo), cartão na tela Comandos da
  Sophia com parâmetros (canal, título, descrição, campos, imagem,
  thumbnail, rodapé, cor), permissão Gerenciar mensagens e prévia da
  embed de boas-vindas. **Requisito de back-end:** o bot Sophia atual
  não tem comando de embed (só `!ping`/`!status`/`!help`, cargos e
  menção), então postar de verdade aguarda Dohko/Michel implementarem
  `/embed` e `!embed` no bot. i18n PT-BR/EN/ES e testes (33/33).
- Mensagens de Entrada/Saída + Editor de Mensagem no painel (PR nº 31):
  entrada (canal, deletar após segundos, 0 = nunca), saída e DM com
  prévias editáveis; editor com templates (confirmação), importar
  embed/mensagem em JSON, modo básico/Components V2, visual/JSON,
  formatar, testar, placeholders `{@user}`/`{user.*}`/`{guild.*}`,
  embeds (cor/autor/título/descrição/fields/imagem/thumbnail/rodapé)
  e linhas de botões 5×5. RBAC por `guild_id`; demo em memória; real
  persiste canal/ligar/título/descrição/cor/imagem pelo contrato
  existente e marca o restante como aguardando endpoint. i18n
  PT-BR/EN/ES, acessibilidade e testes (32/32).
- Comandos de Diversão no catálogo do painel (PR nº 31): `/evento
  entrar|stats|inventario|rank|sair|boost`, `/dancadascadeiras`,
  `/ship`, `/rolar`, `/girarmoeda`, `/oraculo`, `/cancelar`,
  `/jogosvorazes`, `/invocar`, `/jankenpon`, `/avaliar waifu|husbando`
  e `/texto maiusculo|minusculo|zombar|qualidade`, com descrições,
  sinônimos pelo prefixo, selo Sophia de Bolso, toggle por `guild_id`,
  RBAC, i18n PT-BR/EN/ES e testes.
- Comandos de Moderação no catálogo do painel (PR nº 31): `/baninfo`,
  `/painel` (Sophia de Bolso), `/limpar`, `/modlog`, `/ban`, `/kick`,
  `/warn`, `/mute`, `/unban`, `/unmute`, `/unwarn`, `/warnlist` e
  `/lock`, com descrições, sinônimos pelo prefixo do servidor, toggle
  por `guild_id` e RBAC (demo em memória; real somente leitura até
  endpoint, 401/403 com motivo), i18n PT-BR/EN/ES e testes.
- Catálogo detalhado de Comandos da Sophia no painel (PR nº 31): atalhos
  de categoria, busca por nome/descrição/sinônimos, cards slash com
  sinônimos pelo prefixo do servidor, selo Sophia de Bolso, menus de
  contexto e toggle por `guild_id` (demonstração sinalizada em memória;
  com back-end, somente leitura honesto até endpoint, RBAC 401/403 com
  motivo), i18n PT-BR/EN/ES e acessibilidade.
- Mapa das 35 funcionalidades (`docs/mapa-35-funcionalidades.md`, lista
  oficial ainda a validar) e telas de Sugestões, Enquetes, Lembretes e
  Aniversários, Verificação/Antirraid e Ranking de XP no painel
  (demonstração sinalizada, RBAC por `guild_id`, i18n PT-BR/EN/ES).
- Telas da Sophia em TypeScript (PR nº 31): página principal ilustrada com
  identidade visual própria, login via SSO do Discord (`identify`/`guilds`,
  nunca `bot`), janela de escolha de servidores, painel com menu lateral e
  Menu × Funcionalidade × Subfuncionalidade filtrado por perfil/`guild_id`,
  favoritos persistidos, dispositivos/sessões (contrato do PR nº 36),
  Premium para Servidores (Básico R$ 34,99 / Completo R$ 59,99), i18n
  PT-BR/EN/ES, tema claro/escuro e acessibilidade. Modo demonstração
  sinalizado sem back-end; sem sessão/estado em `localStorage`. UX de todas
  as jornadas em `docs/ux-jornadas-sophia.md`.
- Back-end para o front-end da Rebeca (PR nº 31), integrado ao painel
  existente: `GET /api/frontend/bootstrap` (usuário, CSRF, guilds
  administráveis e catálogo de módulos) e
  `GET /api/guilds/<id>/modules/<modulo>` com dados reais por `guild_id`
  (visão geral, comunidade, segurança, engajamento, registros e conta);
  módulo sem back-end devolve `data: null` com motivo, sem dado fictício
  como real, e plano devolve assinatura `null` + catálogo aprovado.
  SSO recusa escopo `bot` no login (só `identify`/`guilds`). Contrato em
  `docs/backend-frontend.md`.

### Alterado
- Decisão sobre CQRS registrada no DAS (`docs/architecture.md`, ADR-11):
  não adotar CQRS agora — a Sophia ainda é pequena e Ports & Adapters já
  separa bem leitura e escrita; CQRS será reavaliado quando a leitura
  crescer muito mais que a escrita (dashboard, eventos/auditoria, muitos
  servidores), começando por projeções de leitura pontuais. Somente
  documentação.
- DAS (Documento de Arquitetura de Software) atualizado em
  `docs/architecture.md`: visão, contexto, requisitos arquiteturais,
  módulos atuais (bot Gateway, painel/SSO, embeds, reaction roles,
  eventos de membros, persistência MongoDB/relacional/JSON, CI/CD,
  Docker, monitoramento e SonarQube), diagramas UML em Mermaid (casos de
  uso, componentes, classes, sequências de SSO/reaction role/boas-vindas
  e implantação), ADRs resumidas, qualidade/segurança/observabilidade e
  análise de escalabilidade Scale Cube X/Y/Z (Y bom pelas camadas; X
  limitado hoje por processo único, sessões em memória e bancos locais;
  caminho futuro com sharding, sessões compartilhadas e hospedagem
  definitiva). Índice de docs atualizado. Somente documentação.

### Adicionado
- Tabela oficial de preços registrada (Sr. Cléo, 2026-12-16): Premium
  Básico R$ 34,99/mês e Completo R$ 59,99/mês; especificação técnica,
  DAS, wiki e documentos de UX/front alinhados.
- Telas de CRUD completas da administração do time: **Usuários, Perfis,
  Permissões e Funcionalidades** (listar, criar, editar e excluir) no
  painel, com API `GET|POST|PUT|DELETE /api/admin/users|profiles|
  permissions|features` (funcionalidade `users.manage` + CSRF + auditoria).
  RBAC agora é dinâmico: perfil cadastrado na tela define as
  funcionalidades efetivas do usuário; guardas de integridade (código
  imutável, exclusão bloqueada quando em uso, ninguém exclui a si mesmo
  nem o último administrador ativo). Catálogo padrão semeado na subida
  do painel quando os três cadastros estão vazios, incluindo a
  funcionalidade `users.manage` que faltava no catálogo.
- Plano de escala para 1 milhão de usuários em `docs/scalability.md`
  (e resumo na wiki, `docs/wiki/Escalabilidade.md`; seção no DAS):
  avaliação honesta de que hoje a Sophia não está apta para esse
  volume (processo único sem sharding, sessões em memória, bancos
  locais/VM, sem cache/filas, hospedagem local), arquitetura-alvo
  (sharding do bot, painel stateless com sessões compartilhadas,
  MongoDB replica set/sharding, PostgreSQL com pool/réplicas, cache,
  filas, rate limits do Discord, hospedagem definitiva, observabilidade
  e testes de carga) e etapas por faixa (~10 mil, ~100 mil, ~1 milhão)
  com gatilhos medidos. Índice de docs e wiki atualizados. Somente
  documentação.
- Boas práticas de segurança documentadas em `docs/security.md` (e resumo
  na wiki, `docs/wiki/Seguranca.md`): segredos só por ambiente, rotação
  de token/segredos expostos, 2FA nas contas do time
  (GitHub/Discord/Slack/Trello), proteção de branches `main`/`develop`,
  HTTPS/reverse proxy do painel, permissões mínimas do bot, RBAC e
  senhas com hash, auditoria, backup de MongoDB/PostgreSQL com
  restauração testada, dependências atualizadas, SonarQube/CI, resposta
  a incidente e checklist de segurança para produção. Índice de docs e
  wiki atualizados. Somente documentação.
- Wiki do projeto versionada em `docs/wiki/` (Home, Arquitetura/DAS,
  Instalação e VM, Painel e administração, Banco de dados/MER, CI/CD e
  Docker, Monitoramento, Contribuindo/Git Flow e barra lateral), em
  pt-BR e linkando para a documentação existente, com guia curto
  (`docs/wiki/Publicar-na-wiki-do-GitHub.md`) para publicar na aba Wiki
  do GitHub, que não é acessível pela integração atual. Somente
  documentação.
- Modelo de dados e RBAC: proposta de MER + MongoDB em
  `docs/data-model.md` (para Cléo Gomes e Michel Piroutek definirem
  MER/SGBD) e entidades/repositories em `bot/registry.py` — time de
  desenvolvimento, perfis, permissões e funcionalidades (usuário tem
  perfil, perfil tem permissões, permissão libera funcionalidade),
  usuários Discord, sessões, templates e agendamentos de embed — ligados
  ao MongoDB pela fábrica de `bot/storage.py` (fallback JSON/SQL),
  complementando usuários de administração/auditoria da área do time.
  Scripts idempotentes em `deploy/mongodb/` (coleções, validadores JSON
  Schema, índices e seed do catálogo RBAC, sem criar usuário/senha) e
  comando de CLI `rbac-seed`. Testes com fakes, sem banco real.
- Área de administração do time no painel (visão privada): login
  usuário/senha próprios de cada membro (hash PBKDF2 com salt, sem
  texto puro, bloqueio por tentativas, CLI `panel-admin`) e/ou SSO
  Discord por `SOPHIA_ADMIN_USER_IDS` (sem senha compartilhada), RBAC
  usuário→perfil→permissões por funcionalidade
  (`dashboard.view`/`events.view`/`users.manage`), dashboard de status
  (painel/bot/bancos/métricas), visão geral de servidores/configurações
  e registro de eventos/auditoria de tudo que acontece no painel
  (quem fez o quê, quando), persistido no mesmo backend
  (JSON/MongoDB/relacional/hybrid). Guia em `docs/admin-area.md`.
- Monitoramento (Prometheus + Grafana): endpoint `GET /metrics` no painel
  em formato Prometheus só com a stdlib (requisições por método/rota/status
  com rota normalizada, duração, uptime; token opcional
  `SOPHIA_METRICS_TOKEN`), `docker-compose.monitoring.yml` separado
  (Prometheus, Grafana com dashboard provisionado, Alertmanager e
  blackbox-exporter com healthchecks do painel e dos bancos; exportadores
  MongoDB/PostgreSQL opcionais via profile `db`), alertas básicos
  (painel fora, probe falhando, erros 5xx, exportador fora) e guia em
  `docs/monitoring.md`. Portas só em `127.0.0.1`; senhas só por ambiente.
- Docker: `Dockerfile` (Python 3.12, `.[bot,mongo,postgres]`, usuário
  não-root, healthcheck em `/healthz`), `docker-compose.yml` com bot,
  painel (porta 8000), MongoDB e PostgreSQL (volumes, healthchecks,
  `restart: unless-stopped`), `.env.example` sem segredos e
  `.dockerignore`. Sophia completa sobe/atualiza com
  `docker compose up -d --build`, sem terminais abertos e voltando
  sozinha após reinício da VM. Guia em `docs/docker.md`; CI valida o
  build da imagem.
- CI/CD: GitHub Actions (`.github/workflows/ci.yml`) em PR e push para
  `develop`/`main` — testes Python, gerador de embeds (JS + Python),
  `tsc --noEmit` e varredura de segredos; em push para `develop` gera
  o artefato zip da baseline. CD na VM por modelo *pull*:
  `deploy/update.sh` (git pull fast-forward, `pip install ".[bot]"`,
  restart dos serviços, checagem `/healthz`, rollback em falha)
  disparado a cada 5 minutos por `deploy/sophia-update.timer`/`.service`;
  segredos só em `/etc/sophia/sophia.env` (600). Guia em
  `docs/ci-cd.md`; serviço do painel passa a ler host/porta do arquivo
  de ambiente. Análise de qualidade SonarQube/SonarCloud opcional no
  CI (`sonar-project.properties`, cobertura Python; token só pelo
  secret `SONAR_TOKEN` — sem ele o job é pulado e o CI não quebra).
- Entrada/saída de membros: bot escuta `on_member_join`/`on_member_remove`
  (intent privilegiada de membros, `SOPHIA_BOT_MEMBERS`; se "Server Members
  Intent" estiver desligada no Developer Portal, sobe mesmo assim sem os
  eventos, com aviso no log) e posta embed de boas-vindas/despedida no
  canal definido por servidor na GUI do painel (seletor de canal para cada
  embed, título/descrição com variáveis `{usuario}`/`{nome}`/`{servidor}`/
  `{membros}`, cor, imagem opcional, toggles separados). Guia em
  `docs/member-events.md`; API/OpenAPI e tipos TypeScript atualizados.
  Testes sem rede real.
- Persistência com MongoDB + banco relacional (Ports & Adapters,
  `bot/storage.py`): repositories com implementações MongoDB e SQL
  (SQLite stdlib / PostgreSQL via `psycopg` opcional), JSON local como
  fallback da VM. Backend só por variáveis de ambiente
  (`SOPHIA_STORAGE_BACKEND`, `SOPHIA_MONGODB_URI`,
  `SOPHIA_MONGODB_DATABASE`, `SOPHIA_DATABASE_URL`), sem segredos no
  código/log; modo `hybrid` (documentos no MongoDB, botões no relacional)
  é o automático quando as duas URIs estão definidas. Drivers como
  dependências opcionais (`.[mongo]`, `.[postgres]`). Guia em
  `docs/database.md`. Testes com fakes/SQLite temporário, sem banco real.
- Cargos por reação (reaction roles) estilo Carl-bot: painéis emoji →
  cargo criados na GUI do painel web (canal, título/descrição, modo,
  pares com emoji Unicode/customizado, mensagem existente por ID ou embed
  novo publicado pela Sophia com as reações), modos `normal`, `unique`,
  `binding`, `verify`, `drop` e `reversed`, eventos raw de reação no
  Gateway (`guild_reactions`, sem intent privilegiada de membros),
  Repository JSON compartilhado painel ↔ bot
  (`SOPHIA_REACTION_ROLES_FILE`), toggle por servidor
  (`reaction_roles_enabled`), rotas HTTP + OpenAPI, tipos TypeScript e
  guia em `docs/reaction-roles.md`. Convite passa a pedir também
  `add_reactions` e `manage_messages` (permissões mínimas, sem
  `Administrator`). Testes sem rede real.
- Documentação de API completa (`docs/api.md` + `docs/openapi.yaml`):
  referência fiel ao código das rotas HTTP do painel/SSO (autenticação,
  sessão, CSRF, respostas e erros 400/401/403/404/413/500/501/502),
  comandos da CLI (`guilds`, `channels`, `messages`, `download`, `sync`,
  `bot`, `invite-url`, `panel`) com opções e saída JSON, comandos e
  interações do bot, formatos JSON (config por servidor, button roles,
  manifest do MVP, payload de embeds/Components V2, templates e
  agendamentos locais), variáveis de ambiente, limites validados e seção
  de teste de saúde/online (REST do Discord com token do bot via
  curl/Postman/SoapUI e comando `guilds`, só com placeholder — nenhum
  segredo). Índice de docs atualizado. Somente documentação.
- Guia completo de instalação na VM (`docs/vm-guide.md`): VirtualBox +
  Ubuntu do zero até a Sophia online e o painel aberto — rede NAT e
  redirecionamento de portas (SSH 2222, painel 8000), copiar/colar e SSH
  pelo PowerShell, instalação, Developer Portal (token, Message Content
  Intent, Bot público, redirect OAuth2), token sem aparecer na tela, bot
  e painel em dois terminais e troubleshooting da instalação real de
  14/12/2026. Índice de docs atualizado.
- Painel web de administração (`panel` na CLI): servidor Python somente com
  a stdlib + telas pt-BR sem build; login SSO com Discord (escopos
  `identify` + `guilds`), lista dos servidores onde o usuário é
  dono/administrador/gerenciar servidor cruzada com onde a Sophia está,
  configuração por servidor (prefixo, mensagem ao mencionar, toggles),
  botões de cargo por servidor e link de convite para outro servidor.
  Autorização por servidor, CSRF, sessão server-side (access token nunca vai
  ao navegador), segredos só por ambiente, JSON compartilhado com o bot
  (repositories recarregam do disco), exemplo systemd em `deploy/`, tipos no
  front-end TypeScript e guia em `docs/admin-panel.md`. Testes sem rede real.
- Integração com qualquer servidor (multi-guild): novo comando CLI
  `invite-url` gera o link de convite OAuth2 (escopos `bot` +
  `applications.commands`, permissões mínimas, sem `Administrator`, sem
  usar o token — só `DISCORD_CLIENT_ID`); configuração separada por
  servidor (`guild_id`) via Repository JSON local
  (`SOPHIA_GUILD_CONFIGS_FILE`), com padrões seguros para servidor novo,
  prefixo/toggles por servidor e tratamento de entrada/saída
  (`on_guild_join`/`on_guild_remove`, saída marca inativo sem apagar);
  tipos `GuildConfig`/`InviteUrlResponse` no front-end TypeScript e guia
  em `docs/multi-server.md` (ligar **Public Bot**, permissões e porquês,
  intents, hospedagem 24/7, verificação a partir de 100 servidores e
  sharding). Comandos existentes inalterados; testes sem rede real.
- Bot online (Gateway do Discord): processo persistente que mantém a Sophia
  online, com presença, comandos `!ping`/`!status`/`!help`, resposta a
  menções e button roles (`sophia:role:<slug>`, mesmo arquivo do gerador de
  embeds). Novo comando CLI `bot` (com `--check`), `discord.py` como
  dependência opcional `[bot]` (CLI/MVP/SSO seguem só com a stdlib),
  camadas domain/config/roles/service/adapter, exemplo de serviço systemd
  em `deploy/` e documentação em `docs/bot-online.md`. Token somente por
  variável de ambiente; testes sem rede real.
- MVP somente leitura completo: comando `sync` (servidores → canais →
  mensagens → anexos → pastas `servidor/canal/data` + `manifest.json` com
  sha256 e deduplicação), adaptadores de armazenamento local e Dropbox
  (Ports & Adapters), tipos no front-end e `docs/mvp-readonly.md`.
  Tokens somente por variáveis de ambiente; testes sem rede real.
- SSO com Discord (OAuth2, escopo `identify`): fluxo authorize/callback,
  troca de code no back-end, leitura de `/users/@me`, sessão em cookie
  assinado HttpOnly, handlers agnósticos de framework, tipos no front-end
  TypeScript e documentação de configuração em `docs/sso-discord.md`.
  Credenciais somente por variáveis de ambiente; testes sem rede real.

## [0.8.0] - 2026-12-14

### Adicionado
- Tabela oficial de preços registrada (Sr. Cléo, 2026-12-16): Premium
  Básico R$ 34,99/mês e Completo R$ 59,99/mês; especificação técnica,
  DAS, wiki e documentos de UX/front alinhados.
- Novo build completo da Sophia (pedido do Sr. Cléo no Slack em 14/12/2026),
  com `BUILD.md` descrevendo projeto, baseline, versão da build, conteúdo,
  requisitos, instalação, configuração, comandos e testes.
- Gerador de embeds via webhooks (fases 1 e 2): builder com preview ao vivo,
  componentes (botões e menus), payload validado e módulo Python de
  button roles (Repository + Service + Handler).
- Documentação estruturada para a equipe em `docs/`, `GIT-FLOW.md` e padrão
  de desenvolvimento (Git Flow + design patterns) aprovado.
- Registro de Dohko como Tech Leader e aprovador de PRs
  (`docs/team-and-roles.md`).

### Alterado
- Versão do projeto atualizada para 0.8.0 (nova baseline do MVP aprovado:
  Sophia somente leitura + gerador de embeds via webhook).


### Alterado
- Projeto renomeado de "Robô de integração com o Discord (Projeto 001)"
  para **Sophia — Assistente Mab Geek** (pasta `sophia-assistente-mabgeek/`),
  mantida a versão 0.1.0 e o pacote Python `mabgeek_discord` por
  compatibilidade de imports.

### Planejado
- Criar o bot com a conta oficial do Discord da Mab Geek, convidá-lo ao
  servidor somente com leitura (View Channel + Read Message History) e
  guardar o token no cofre seguro.

## [0.1.0] - 2026-12-13

### Adicionado
- Tabela oficial de preços registrada (Sr. Cléo, 2026-12-16): Premium
  Básico R$ 34,99/mês e Completo R$ 59,99/mês; especificação técnica,
  DAS, wiki e documentos de UX/front alinhados.
- Cliente Python somente leitura da API REST oficial do Discord (v10):
  listar servidores, listar canais, ler mensagens recentes e baixar anexos,
  com saída em JSON.
- CLI `python -m mabgeek_discord` com subcomandos `guilds`, `channels`,
  `messages` e `download`.
- Token lido somente da variável de ambiente `DISCORD_BOT_TOKEN`
  (nunca em código, arquivo ou chat).
- Front-end TypeScript com tipos espelhando a saída JSON e funções de
  formatação.
- Testes automatizados (pytest, transporte falso, sem rede) e esteira de
  integração contínua (lint + testes + build do front-end).
- Código-fonte comentado em português (docstrings e comentários).

### 2026-12-18 — Header em espanhol sem corte (0.8.30)

Em telas até 1600px o topo fica mais compacto, para o botão “Iniciar sesión con Discord” caber inteiro a 1536px sem cortar na borda direita. Menu, ordem e identidade seguem iguais.

### 2026-12-18 — Menu completo (0.8.29)

- Menu do topo com Suporte, Comandos, Daily, Premium, Wiki, Equipe, Fan Arts, Patrocinadores e Lojinha de Sonhos, nessa ordem, com ícones e âncoras para as seções da página.

### 2026-12-18 — Me adiciona hihi! (0.8.28)

O botão do bloco “Bora deixar o servidor incrível?” agora diz “Me adiciona hihi!” (EN: “Add me, hehe!”; ES: “¡Añádeme, jiji!”). O clique segue abrindo a tela oficial do Discord para adicionar a Sophia Bot ao servidor.

### 2026-12-18 — Menu, idioma e Tema (0.8.26)

O menu do topo ficou como no protótipo e cada item leva à sua seção da página. O idioma escolhido troca os textos das telas e o Tema alterna entre claro e escuro; os dois continuam valendo ao recarregar. Entrar com Discord autentica e abre a escolha de servidores; se o login falhar, volta à página inicial com aviso.

### 2026-12-18 — Login cancelado sem tela crua (0.8.25)

Se o login com Discord for cancelado ou não concluir, a Sophia volta para a página inicial com um aviso amigável e o caminho para tentar de novo — sem tela de erro crua.

### 2026-12-18 — Convite com permissões completas (0.8.24)

Ao adicionar a Sophia Bot pelo botão “Adicionar a Sophia ao meu servidor”, a tela oficial do Discord agora pede permissões completas (Administrator — permitir tudo), para nenhum módulo travar por falta de permissão. Quem convida revisa e confirma no Discord.

### 2026-12-18 — CTA final convida a Sophia Bot (0.8.23)

O botão do bloco “Bora deixar o servidor incrível?” virou “Adicionar a Sophia ao meu servidor”: abre a tela oficial do Discord para escolher o servidor e adicionar a Sophia Bot, com permissões mínimas. Entrar com Discord no topo continua sendo só login do painel.

### 2026-12-18 — Mesma Sophia em todas as seções (0.8.22)

Diversão, XP, Alertas, Customização e Comunidade agora mostram a mesma Sophia de Notícias e Moderação, cada uma no seu contexto. A Comunidade virou um quadro completo de festa com amigas, bolo, calendário, jornal e sugestões.

### 2026-12-18 — Imagens únicas por seção (0.8.21)

Diversão, XP, Alertas, Customização e Comunidade ganharam artes novas da Sophia, no mesmo estilo da imagem de Notícias, cada uma com pose e objetos do seu contexto, sem repetições.

### 2026-12-18 — Imagens das seções (0.8.20)

Cada seção de funcionalidades ganhou imagem própria da Sophia, sem repetições.

# Patch notes — Sophia

### 2026-12-17 — Chip do Painel e rodapé (0.8.18)

O chip Painel de controle agora abre o painel de verdade (login com Discord se deslogado), e o rodapé traz o slogan da Sophia, sem texto interno de proposta.

### 2026-12-17 — Novas seções de funcionalidades (0.8.17)

Diversão, XP e cargos, alertas para criadores, customização e comunidade ganharam seções próprias e originais na página, com botões funcionando. A seção Identidade visual e seu item de menu saíram da página pública.

### 2026-12-17 — Todos os botões da página (0.8.16)

Chips, cards de comandos, paleta e pagamentos clicáveis com ação/feedback; teste de regressão para botão sem handler.

Notas de atualização da **Sophia — Assistente MabGeek**, escritas para a
equipe e para clientes entenderem o que mudou sem precisar ler o código.

> **Regra da casa (Dohko, 2026-12-16): a cada nova atualização/merge, este
> documento é preenchido na mesma entrega.** Nenhum PR é mergeado sem a
> entrada correspondente aqui — vale para funcionalidade, correção,
> documentação, infraestrutura e processo. Se a mudança não afeta o cliente,
> ela entra marcada como **Interno**, mas entra.

## Como ler

- **Não lançado (`develop`)** — já mergeado e testável, ainda sem número de
  versão fechado. É aqui que toda entrega nova entra primeiro.
- **Versões (`vX.Y.Z`)** — quando uma release fecha, o bloco "Não lançado"
  vira a versão publicada, com data, e um bloco novo e vazio nasce no topo.
- Cada entrada traz: o que mudou em linguagem simples, o impacto para quem
  usa e o link do PR para quem quiser o detalhe técnico.
- O [`CHANGELOG.md`](../CHANGELOG.md) continua sendo o registro técnico no
  formato Keep a Changelog; este documento é a versão legível dele. Os dois
  são atualizados juntos, no mesmo PR.

## Processo — atualizar a cada merge

1. **No mesmo PR da mudança**, adicione a entrada no bloco "Não lançado"
   abaixo (data, título curto, 1–3 linhas de impacto, link do PR) e a linha
   correspondente no `CHANGELOG.md`.
2. **Revisor bloqueia o merge** se a entrada estiver faltando — patch notes
   fazem parte da definição de pronto, junto de testes, documentação e card
   do Trello descrito.
3. **Depois do merge**, confira se a entrada ficou no bloco certo e com o
   link do PR correto; corrija no PR seguinte se algo escapou, sem reescrever
   histórico já publicado.
4. **Na release**, renomeie "Não lançado" para `## vX.Y.Z — AAAA-MM-DD`,
   crie um bloco "Não lançado" novo no topo e anote a tag correspondente.
5. **Publicar no canal de atualizações**: depois do merge, a Sophia posta a
   entrada nova como **embed única** no canal de atualizações do servidor
   dela (ver "Publicação no canal de atualizações" abaixo).
6. **Nada de dado fictício como real**: funcionalidade em protótipo/demo é
   descrita como protótipo/demo; número de cliente, servidor ou uptime só
   entra com fonte real.

Modelo de entrada:

```markdown
### AAAA-MM-DD — Título curto da entrega (PR nº N)

- O que mudou, em linguagem de cliente.
- Impacto: o que a pessoa passa a conseguir fazer (ou deixa de sofrer).
- Detalhe técnico: link do PR / documento.
```

## Publicação no canal de atualizações

Depois de cada merge, a entrada nova é enviada para a Sophia postar no
**canal de atualizações do servidor do bot Sophia**, como **embed única**
(título com data/PR, texto da entrada, linha lateral roxa da identidade e
rodapé apontando para este documento). Quem posta é a própria Sophia, pelo
token do bot que já roda no servidor — sem webhook novo e sem segredo novo
em código, documento, card ou chat.

```bash
# Conferir a embed antes (sem rede, sem segredo):
python -m mabgeek_discord publish-patch-notes --dry-run

# Publicar de verdade (na VM/servidor, com o .env carregado):
python -m mabgeek_discord publish-patch-notes
```

Configuração necessária (uma vez, só no `.env` da VM/servidor):

- `DISCORD_BOT_TOKEN` — já existe, é o token atual da Sophia.
- `SOPHIA_UPDATES_CHANNEL_ID` — ID do canal de atualizações (Discord →
  Configurações → Avançado → Modo de desenvolvedor → botão direito no canal
  → Copiar ID). Sem ele, o comando falha dizendo o que falta, em vez de
  postar no canal errado.
- A Sophia precisa de permissão de **Enviar mensagens** e **Incorporar
  links** nesse canal.

Código: `src/mabgeek_discord/patch_notes.py` (leitura da entrada mais
recente, montagem da embed dentro dos limites do Discord e publicação via
cliente existente), testes em `tests/test_patch_notes.py`.

---

## Não lançado (`develop`)

### 2026-12-18 — Scripts de pipeline executáveis (PR nº 97)

- **Interno:** os scripts de deploy das pipelines (`deploy-environment.sh`, `smoke-test.sh` e `switch-production.sh`) agora são versionados como executáveis no Git.
- Impacto: um clone novo do repositório não quebra mais com `Permission denied` nem depende de `chmod` manual via SSM/MFA para rodar o deploy.
- Detalhe técnico: https://github.com/mabgeek/sophia-assistente-mabgeek/pull/97

### 2026-12-18 — Gateway por portas documentado (PR nº 71)

- **Interno:** o `Caddyfile.example` agora documenta o gateway atual por portas — DEV `:8082` → painel `8101`, homologação `:8081/:80` → `8102` e teste `:8080` → `8103` — com blocos comentados de referência.
- Impacto: quem sobe um ambiente novo não precisa redescobrir o roteamento; ressalva registrada no review: o exemplo de `DISCORD_REDIRECT_URI` em HTTP `:8082` está desatualizado frente ao redirect HTTPS via nip.io validado no DEV e deve ser corrigido num PR de docs seguinte.
- Detalhe técnico: https://github.com/mabgeek/sophia-assistente-mabgeek/pull/71

### 2026-12-17 — Hero do DEV corrigido (0.8.15)

- Hero volta à largura do protótipo (sem coluna espremida nem título cortado), onda separadora no lugar certo, tema claro/escuro consistente e códigos hex da paleta legíveis. Saíram da página pública as seções internas de fluxo e cards do Trello, com os itens de menu correspondentes.

### 2026-12-17 — Login com Discord no mesmo host (SSO DEV nip.io × ELB)

- Corrigido o erro *"State inválido no callback (possível CSRF)"* ao entrar
  pelo DEV `https://dev.18.189.147.35.nip.io/` com o redirect apontando
  para o gateway ELB: o cookie de state é host-only e não atravessa hosts.
  Agora o back-end usa o redirect do próprio host (`DISCORD_REDIRECT_URIS`,
  allowlist cadastrada no Developer Portal), cookies `Secure` no host
  HTTPS e login em host não cadastrado recomeça no host canônico.
- Impacto: jornada Entrar com Discord → autorizar → sessão → Escolha um
  servidor volta a fechar no DEV, após Paulo/Dohko cadastrarem o redirect
  do nip.io no Portal, setarem `DISCORD_REDIRECT_URIS` e redeployarem o
  back-end DEV.
- Detalhe técnico: `docs/sso-discord.md`, `docs/ambientes-urls.md`.

### 2026-12-17 — Visual do DEV corrigido (0.8.14)

- Selo do hero sem esticar, painel não aparece mais na página pública, paleta de cores legível sem corte, mensagens em inglês/espanhol sem resíduo em português e demonstração só pelo link explícito `?demo=1`.

### 2026-12-17 — Botões do painel corrigidos (0.8.13)

- Salvar alterações e toggles da Visão geral funcionando, auditoria real com busca/filtro/exportar e controles sem back-end desabilitados com motivo, sem botão morto.

### 2026-12-17 — Index na escala do protótipo (0.8.12)

- Topo/hero 1240px, seções 1120px, arte do hero rente à base e comandos compactos, como no protótipo aprovado.

### 2026-12-17 — Topo fiel ao protótipo e botões funcionando (0.8.11)

- Topo na escala do protótipo, sem pill no INÍCIO, PT-BR com chevron, Tema com sol e sem Sair deslogado; menu, idioma, tema e Entrar respondem ao clique.

### 2026-12-17 — Card do hero no formato do protótipo (0.8.10)

- Mascote do hero no card vertical do protótipo, sem encolher em quadro quadrado; teste confere os bytes exatos das artes.

### 2026-12-17 — Página principal traduzida, tema claro/escuro e hero/comandos na escala do protótipo (0.8.9)

- Página principal inteira em PT-BR, inglês e espanhol, incluindo os cards de comandos.
- Tema escuro do protótipo como padrão, com opção clara valendo para a página inteira.
- Botões e selos do hero na mesma linha no desktop; seção de comandos maior, na escala do protótipo.

### 2026-12-17 — Fundo escuro fiel aos prints em todas as seções (0.8.8, PR nº 68)

- Fundo escuro do protótipo em todas as seções da página principal, comandos em cards escuros e artes inteiras sem corte.

### 2026-12-17 — Página principal igual ao protótipo aprovado (0.8.7)

- Diagramação corrigida seção a seção (topo, hero, Transforme/Notícias/Moderação, Comandos, Identidade, Premium, Fluxo, CTA e footer), desktop e mobile.
- Imagens inteiras em quadro quadrado, sem corte.


### 2026-12-16 — Front-end 0.8.4: login Discord fail-closed

- Sem `auth.configured=true` do back-end (bootstrap/401), Entrar com Discord não redireciona: modal amigável + demonstração sinalizada. Evita `client_id=PENDENTE_CONFIGURAR` / “Formato de formulário inválido”. Back-end precisa configurar Client ID/redirect por ambiente (DEV :8082, tst :8080, hml :8081) com segredos só no cofre e sinalizar `auth.configured`. Back-end do PR nº 56 preservado.

### 2026-12-16 — Hero igual à referência aprovada, 0.8.3 (PR nº 55)

- Topo/hero escuros roxos, mascote em card à esquerda e botões da referência; demo no DEV com `?demo=1`, sinalizada e sem dado real.

### 2026-12-16 — DAS v2.3: as 3 peças da Sophia (Interno)

- DAS atualizado com as 3 peças definidas pelo Sr. Cléo: client/bot
  Discord, server/SaaS e portal e-commerce, com mapa mental, UML e
  status honesto de cada peça. Bot fora da máquina local, tudo na AWS.

### 2026-12-16 — Back-end dos módulos Moderação, Suporte, Conteúdo e Voz

- Os quatro módulos do painel ganharam back-end real por servidor:
  configuração persistida, automod e casos de moderação, fila de
  tickets, anúncios com aprovação/publicação e configuração de canais
  de voz temporários (criação automática é a etapa seguinte).
- Impacto: as telas da referência oficial passam a ler e salvar dados
  reais nesses módulos, sem dado fictício; catálogo de planos atualizado
  para a tabela oficial (Premium Básico R$ 34,99 / Completo R$ 59,99).

### 2026-12-16 — Patch notes DEV da baseline até o PR nº 49 (Interno)

- Documento `docs/patch-notes-dev.md` registrado no Git a pedido do Sr. Cléo: baseline `develop` até o PR nº 49 (commit `5b2fab1`) com front/UX, back-end/bot e infra/ambientes, limitações e critérios de aceite.
- Impacto: geração da baseline DEV/pessoal passa a ter documento único de referência.


### 2026-12-16 — Referência oficial das telas registrada (Interno)

- Registrada a conferência do PR nº 47 contra a versão acumulativa das
  telas da Rebeca (`docs/referencia-oficial-telas.md`): o PR nº 47 cobre
  a identidade; as telas vêm da `develop` completa. tst/hml só estão
  prontos com baseline completa, smoke verde e validação visual da
  Rebeca contra a referência.

### 2026-12-16 — Front-end 0.8.1: tela do cliente sem dados internos

- Correção PATCH 0.8.1: removidos dados internos da tela do cliente; rodapé público só com `Sophia v0.8.1 · build sophia-assistente-alpha-build-0.8.1`. Breadcrumb, patch notes e pipeline seguem apenas nos documentos internos. Publicar primeiro em DEV com URL para conferência.

### 2026-12-16 — Tabela oficial de preços registrada (Interno)

- O Sr. Cléo definiu a tabela oficial: **Premium Básico R$ 34,99/mês**
  e **Premium Completo R$ 59,99/mês**. Especificação técnica, DAS,
  wiki e documentos de UX/front atualizados; catálogo do back-end
  ainda deve ser atualizado do valor anterior antes de cobrar.

### 2026-12-16 — Identidade visual aprovada na página principal (PR nº 47)

- A página principal passou a usar as **artes aprovadas da Sophia**
  (mascote ilustrada rosa/roxo/ciano, versionadas em `frontend/assets/`)
  na marca e no hero, com o título em degradê rosa/roxo/ciano — sem o
  emoji de coruja genérico visto no gateway.
- Impacto: a identidade que o Sr. Cléo aprovou é a que aparece no
  ambiente publicado; o deploy precisa servir `frontend/assets/` junto
  de `index.html`, `styles.css` e `dist/`.
- Preços Premium exibidos são a **tabela oficial definida pelo
  Sr. Cléo em 2026-12-16**: Premium Básico R$ 34,99/mês e Completo
  R$ 59,99/mês, substituindo o valor anterior (R$ 29,90/mês ou
  12× R$ 25,90).
- Detalhe técnico: https://github.com/mabgeek/sophia-assistente-mabgeek/pull/47

### 2026-12-16 — Desenho do gateway AWS, tokens e comercial no DAS (Interno)

- O documento de arquitetura ganhou a seção do gateway AWS entre o
  cliente e o servidor, do gerenciador de tokens que expiram em 7 dias
  (incluindo token por ordem de serviço e por campanha, com revogação),
  da revogação do painel em caso de inadimplência do plano mensal e da
  guarda confiável dos dados comerciais (cliente, ID do Discord, ordem
  de compra, OS e confirmação de pagamento).
- Impacto: é desenho para conferência das regras de negócio, ainda sem
  código novo — nada muda para quem usa a Sophia hoje.
- Detalhe técnico: `docs/architecture.md` §5.5 e
  `docs/especificacao-tecnica.md` §3.5.

### 2026-12-16 — Gate de aprovação para produção (PR nº 45, Interno)

- Registrada a decisão do Sr. Cléo: **ir para produção (PRD) exige
  aprovação de Michel Piroutek (arquiteto de negócios) e do Sr. Cléo
  (arquiteto de soluções), além do GMUD aprovado**. A regra entrou no
  documento de ambientes/URLs, nos dois GMUDs, nas pipelines e na wiki.
- Impacto: nenhum gate foi ativado; produção segue desligada até as
  aprovações existirem e serem registradas.
- Detalhe técnico: https://github.com/mabgeek/sophia-assistente-mabgeek/pull/45

### 2026-12-16 — Documento de ambientes e URLs (Interno)

- A Sophia ganhou a **fonte única das URLs dos ambientes**
  (`docs/ambientes-urls.md`, ligada no índice e na wiki): dev, tst,
  homologação e produção blue/green, front e back separados, com
  responsável de cada um e o estado honesto de cada URL.
- Impacto: ninguém precisa caçar endereço no chat. Homologação
  segue **sem URL no ar** (bootstrap com o Paulo; URL nativa a
  publicar no documento), tst ainda sem URL no ar (URL pública
  requerida para os QAs) e produção
  desligada até o GMUD aprovado — nada de URL inventada.

### 2026-12-16 — Pipelines separadas de front-end e back-end (PR nº 41, Interno)

- As esteiras de desenvolvimento, teste (tst) e homologação agora são
  **separadas por componente**: front-end com a Rebeca e back-end com
  o Dohko, cada uma com CI próprio, gatilho só pelos arquivos do
  componente e ambiente próprio. Mudança só de tela não implanta o
  back, e vice-versa.
- O ambiente de teste (tst) fica **preparado** com disparo manual;
  sem QAs ainda, a promoção segue **dev -> hml direto**, como decidiu
  o Sr. Cléo. Produção continua **blue/green** geral, com o Paulo, e
  só ativa com **GMUD aprovado**.
- Impacto: entregas de front e back deixam de travar uma à outra.
  Deploy real continua desligado pelo gate até a AWS/bootstrap
  subirem; domínio será solucionado nesta semana.
- Detalhe técnico: [PR nº 41](https://github.com/mabgeek/sophia-assistente-mabgeek/pull/41),
  `docs/pipelines.md` e página `docs/wiki/Pipelines-e-ambientes.md`.

### 2026-12-16 — Comando de embed e liga/desliga de comandos por servidor

- Quem gerencia mensagens ou o servidor agora publica **embed único**
  direto no canal com `!embed Título | Descrição | cor: #5865F2 |
  imagem: URL | rodapé: texto | campo: Nome=Valor` ou pelo slash
  `/embed` — título, descrição, campos, imagem, rodapé e cor, com erro
  claro para quem não tem permissão.
- A tela de comandos do painel ganhou back-end real: catálogo dos
  comandos da Sophia com **liga/desliga por comando e por servidor**,
  salvo no servidor; o bot respeita o desligamento na hora.
- A Sophia parou de responder a ajuda a cada menção: agora só responde
  a menção no canal configurado do servidor (`mention_channel_id`);
  sem canal definido, fica em silêncio. Ajuda completa só no canal de
  comandos, com cooldown de 30 segundos por canal (`!help` e `/help`).
- Cargos por reação já estavam completos (painel publica, reação
  atribui/remove, modo único exclusivo) — falta só o teste real no
  Discord com a hierarquia de cargos conferida.

### 2026-12-16 — Especificação técnica de todas as funcionalidades (PR nº 38, Interno)

- A Sophia ganhou a **especificação técnica completa**
  (`docs/especificacao-tecnica.md`, v1): todas as funcionalidades por
  jornada/módulo, com regras, permissões, dados, critérios de aceite e
  **status honesto** de cada uma — mergeado, em PR aberto, preparado
  localmente ou planejado — além de matriz de rastreabilidade e
  perguntas abertas com dono.
- Impacto: equipe, Michel e Sr. Cléo revisam o produto inteiro num
  documento só, sem confundir o que já existe com o que é plano. A v1
  aguarda a revisão deles.
- Detalhe técnico: [PR nº 38](https://github.com/mabgeek/sophia-assistente-mabgeek/pull/38); página-resumo na wiki
  (`docs/wiki/Especificacao-tecnica.md`) ligada na Home e no índice de
  documentação.

### 2026-12-16 — Esteiras de desenvolvimento, teste, homologação e produção blue/green (PR nº 37, Interno)

- A Sophia ganhou as **pipelines por ambiente**: teste em todo PR,
  desenvolvimento a cada merge na `develop`, homologação em
  `release/*`/tag rc para validação antes de produção e produção
  **blue/green** — a versão nova sobe na cor inativa, passa por
  healthcheck/smoke sem tráfego e só recebe o tráfego após
  aprovação; a cor anterior continua no ar para rollback rápido.
- Impacto: quando a AWS subir, publicar deixa de ser manual e
  arriscado; se algo der errado, volta para a cor anterior em
  minutos. Por enquanto o deploy real nasce **desligado** (gate) e
  a Sophia continua na VM local.
- Pré-requisito registrado: **GMUD aprovado** antes de ativar
  produção (artefato do Paulo em `docs/gmud/gmud-esteiras-sophia.md`,
  aguardando aprovação de Sr. Cléo, Nones e TL).
- Detalhe técnico: [PR nº 37](https://github.com/mabgeek/sophia-assistente-mabgeek/pull/37),
  `docs/pipelines.md` e página `docs/wiki/Pipelines-e-ambientes.md`.

### 2026-12-16 — Gerenciar sessões e dispositivos (PR nº 36)

- Agora dá para ver as sessões ativas da sua conta, encerrar um
  dispositivo específico ou encerrar todas as sessões de uma vez.
- Impacto: se você logou em outro computador ou suspeita de acesso
  indevido, encerra na hora; suas configurações e preferências salvas
  continuam intactas.
- Detalhe técnico: contrato em `docs/backend-frontend.md`
  (bootstrap/estado/sessões pelo back-end, sem estado paralelo no cliente).

### 2026-12-16 — Servidores favoritos guardados no servidor (PR nº 35)

- O painel agora guarda os **servidores favoritos** de cada usuário no
  servidor (`favorite_guild_ids` no estado do front-end): favoritar num
  aparelho vale em todos, e continua lá depois de sair e entrar de novo.
- Só dá para favoritar servidor que a pessoa administra; limpar é uma
  ação explícita. Nada fica guardado só no navegador.
- Impacto: a janela de escolha de servidores mostra os favoritos no topo
  sem depender do aparelho.
- Detalhe técnico: [PR nº 35](https://github.com/mabgeek/sophia-assistente-mabgeek/pull/35),
  contrato em `docs/backend-frontend.md`.

### 2026-12-16 — Patch notes da Sophia e publicação no canal de atualizações

- Nasce este documento: histórico por versão/data em linguagem de
  equipe/cliente, cobrindo as entregas até o PR nº 33.
- Regra nova: **a cada atualização/merge, as patch notes são preenchidas na
  mesma entrega** — sem entrada, o revisor bloqueia o merge.
- Depois do merge, a Sophia posta a entrada como **embed única** no canal de
  atualizações do servidor dela (`publish-patch-notes`), com configuração só
  por ambiente e sem expor segredo.
- Impacto: cliente e equipe acompanham o que mudou sem ler código.


### 2026-12-16 — Sessão que não desloga à toa, breadcrumb e estado guardado (PR nº 33)

- Entrar com Discord agora mantém a sessão **guardada no servidor**, com
  validade rolante de 7 dias: reiniciar o painel não desloga mais ninguém e
  o acesso renova sozinho enquanto a pessoa usa.
- O painel ganhou **breadcrumb** (Início > Painel de controle > servidor >
  módulo) e **memória de estado**: servidor escolhido, módulo, tema e idioma
  voltam como estavam ao retornar.
- Regra clara: dado **não salvo** é perdido se a sessão cair — sem rascunho
  escondido no navegador. O que foi salvo permanece mesmo após sair/expirar.
- Impacto: menos login repetido, navegação orientada e nenhuma surpresa com
  formulário pela metade.
- Detalhe técnico: [PR nº 33](https://github.com/mabgeek/sophia-assistente-mabgeek/pull/33),
  especificação no DAS §5.2 (`docs/architecture.md`).

### 2026-12-16 — Back-end pronto para o front-end novo (PR nº 32)

- O back-end em Python passou a alimentar as telas novas da Rebeca com dados
  **reais por servidor (`guild_id`)**: visão geral, comunidade, segurança,
  engajamento, registros e conta.
- Módulo ainda sem back-end responde "sem dados ainda" com o motivo — nada
  de número inventado aparecendo como se fosse real.
- "Entrar com Discord" é só autenticação: o login não pede mais permissão de
  convite do bot.
- Impacto: as telas novas podem sair do protótipo e mostrar a verdade de
  cada servidor.
- Detalhe técnico: [PR nº 32](https://github.com/mabgeek/sophia-assistente-mabgeek/pull/32),
  contrato em `docs/backend-frontend.md`.


### 2026-12-16 — Painel ligado aos comandos reais (PR nº 31 + nº 39)

- Comandos da Sophia mostra os comandos reais do bot com liga/desliga
  salvo no servidor; embed já pode ser usado no Discord por quem
  gerencia mensagens/servidor (teste real pendente).
- Canais de Comandos define onde a Sophia responde a menções
  (anti-spam) e painéis de cargos por reação podem ser excluídos.

### 2026-12-16 — Página principal sem números inventados (PR nº 31)

- Removidas as métricas fictícias da página principal (servidores,
  mensagens por mês e uptime) que ainda não vêm da API.
- Impacto: a Sophia só anuncia número público quando ele for real.
- Detalhe técnico: PR nº 31 · `frontend/index.html`.

### 2026-12-16 — Comandos utilizáveis e cargos por reação (PR nº 31)

- O Painel de controle ganhou teste de comando (simulação honesta do
  que o bot já responde), liga/desliga geral de comandos salvo no
  servidor e montagem completa de painéis de cargos por reação:
  pares emoji → cargo, prévia e simulação da escolha exclusiva.
- Impacto: dá para conferir comando e painel antes de publicar, sem
  fingir execução real. Toggle por comando, comandos novos no bot e
  excluir painel real ainda aguardam o back-end (Dohko/Michel).

### 2026-12-16 — Comando /embed especificado; bot ainda sem embed (PR nº 31)

- O painel ganhou a especificação do comando `/embed` (e `!embed` pelo
  prefixo): título, descrição, campos, imagem, rodapé e cor, com prévia
  da embed de boas-vindas na tela Comandos da Sophia.
- Impacto honesto: o bot Sophia atual não tem comando de embed, então a
  embed de boas-vindas ainda não pôde ser postada por ele no canal de
  testes; falta o back-end implementar `/embed`/`!embed` (Dohko/Michel)
  ou autorizar outro bot de embed até lá.
- Detalhe técnico: PR nº 31 · `docs/frontend-telas-sophia.md`.

### 2026-12-16 — Mensagens de Entrada/Saída e Editor de Mensagem (PR nº 31)

- A tela de boas-vindas virou Mensagens de Entrada/Saída completa:
  canal, deletar após alguns segundos, mensagem de saída, DM para
  novatos e um Editor de Mensagem com templates, importar JSON, modo
  básico/Components V2, visual/JSON, testar, placeholders, embeds com
  fields e botões.
- Impacto: dá para montar e validar as mensagens no ambiente de teste;
  no servidor real já salvam canal, ligar/desligar, título, texto, cor
  e imagem — deletar após, DM, fields e botões aguardam o back-end.
- Detalhe técnico: PR nº 31 · `docs/frontend-telas-sophia.md`.

### 2026-12-16 — Comandos de Diversão no catálogo (PR nº 31)

- Nova categoria Diversão com evento (entrar/stats/inventário/rank/
  sair/boost), dança das cadeiras, ship, rolar, girar moeda, oráculo,
  cancelar, jogos vorazes, invocar, jankenpon, avaliar waifu/husbando
  e textos divertidos, com sinônimos e ativar/desativar por servidor.
- Impacto: dá para validar a categoria completa no ambiente de teste;
  salvar de verdade depende do endpoint do back-end.
- Detalhe técnico: PR nº 31 · `docs/frontend-telas-sophia.md`.

### 2026-12-16 — Comandos de Moderação no catálogo (PR nº 31)

- A categoria Moderação do catálogo ganhou `/baninfo`, `/painel`,
  `/limpar`, `/modlog`, `/ban`, `/kick`, `/warn`, `/mute`, `/unban`,
  `/unmute`, `/unwarn`, `/warnlist` e `/lock`, com descrição, sinônimos
  pelo prefixo do servidor e ativar/desativar por servidor.
- Impacto: a equipe moderadora valida todos os comandos de moderação no
  ambiente de teste; salvar de verdade depende do endpoint do back-end
  (no painel real, somente leitura com o motivo).
- Detalhe técnico: PR nº 31 · `docs/frontend-telas-sophia.md`.

### 2026-12-16 — Catálogo detalhado de Comandos da Sophia (PR nº 31)

- A tela Comandos da Sophia ganhou atalhos de categoria, busca e cards
  com descrição, sinônimos pelo prefixo do servidor, selo Sophia de
  Bolso e ativar/desativar por servidor — incluindo `/sophia …`,
  `/webhook …`, `/user …`, `/expressions …`, `/servidor …` e menus de
  contexto.
- Impacto: dá para validar o catálogo completo no ambiente de teste;
  salvar ativar/desativar de verdade depende do endpoint do back-end
  (no painel real, somente leitura com o motivo).
- Detalhe técnico: PR nº 31 · `docs/frontend-telas-sophia.md`.

### 2026-12-16 — Mapa das 35 funcionalidades e 5 telas novas (PR nº 31)

- Sugestões, Enquetes, Lembretes e Aniversários, Verificação/Antirraid e
  Ranking de XP ganharam telas funcionais no painel (demonstração
  sinalizada), e o mapa das 35 funcionalidades ficou documentado.
- Impacto: dá para validar as jornadas novas no ambiente de teste; dados
  reais dependem dos endpoints do back-end.
- Detalhe técnico: PR nº 31 · `docs/mapa-35-funcionalidades.md`.


### 2026-12-16 — Painel da Sophia: página principal, login com Discord e painel completo (PR nº 31)

- A Sophia ganhou a cara nova: página principal ilustrada, entrada com a
  conta do Discord (só autenticação, sem convidar o bot), escolha do
  servidor e painel com menu lateral para configurar cada funcionalidade.
- Impacto: quem administra uma comunidade consegue navegar por todas as
  áreas (comunidade, moderação, suporte, conteúdo, voz, registros e
  Premium) num lugar só, com permissões conforme o perfil no servidor.
- Premium para Servidores: Básico R$ 34,99/mês e Completo R$ 59,99/mês
  (anual com desconto); compra ainda em demonstração, sem cobrança.
- Detalhe técnico: [PR nº 31](https://github.com/mabgeek/sophia-assistente-mabgeek/pull/31),
  UX em `docs/ux-jornadas-sophia.md`.
### 2026-12-15 — Administração do time completa no painel (PR nº 30)

- Telas de **Usuários, Perfis, Permissões e Funcionalidades** com criar,
  editar e excluir, e permissão efetiva vindo do perfil cadastrado.
- Proteções: ninguém exclui a si mesmo nem o último administrador ativo;
  cadastro em uso não pode ser apagado.
- Detalhe técnico: [PR nº 30](https://github.com/mabgeek/sophia-assistente-mabgeek/pull/30).

### 2026-12-15 — Instalação da VM automatizada (PR nº 29)

- Script que instala a Sophia na VM nova sem passo manual repetitivo;
  atualização continua sendo `git pull` por SSH, sem zip.
- Detalhe técnico: [PR nº 29](https://github.com/mabgeek/sophia-assistente-mabgeek/pull/29),
  guia em `docs/vm-guide.md`.

### 2026-12-15 — Planos e decisões registrados (PRs nº 25–28) — Interno

- Wiki do projeto versionada no repositório (PR nº 25).
- Boas práticas de segurança documentadas: segredos só por ambiente, 2FA,
  proteção de branches, backup testado (PR nº 26).
- Decisão de arquitetura: não adotar CQRS agora (ADR-11, PR nº 27).
- Plano de escala para 1 milhão de usuários, com avaliação honesta do que
  falta e etapas por gatilho medido (PR nº 28).

### 2026-12-15 — Dados, RBAC e área do time (PRs nº 22 e 24)

- Área de administração do time com login próprio, perfis/permissões por
  funcionalidade, dashboard de status e auditoria de quem fez o quê
  (PR nº 22).
- Modelo de dados (MER/MongoDB) e entidades de RBAC ligadas ao banco, com
  scripts idempotentes de coleções/índices/seed (PR nº 24).
- Detalhe técnico: `docs/admin-area.md`, `docs/data-model.md`.

### 2026-12-15 — Arquitetura documentada (PR nº 21) — Interno

- DAS atualizado: módulos, diagramas UML, decisões (ADRs) e análise de
  escalabilidade em `docs/architecture.md`.

### 2026-12-15 — Monitoramento e Docker (PRs nº 19 e 20)

- Sophia completa com Docker Compose: bot, painel, MongoDB e PostgreSQL com
  um comando (PR nº 19).
- Monitoramento Prometheus + Grafana, endpoint `/metrics`, healthchecks e
  alertas básicos (PR nº 20).

### 2026-12-15 — CI/CD ligado (PR nº 18)

- GitHub Actions rodando testes a cada PR, SonarQube opcional e atualização
  automática da VM. É o que garante que merge só entra com CI verde.

### 2026-12-15 — Boas-vindas, despedida e persistência (PR nº 17)

- Eventos de entrada/saída de membros com embeds configuráveis por canal.
- Persistência em MongoDB/relacional, com JSON como reserva.

### 2026-12-15 — Cargos por reação estilo Carl-bot (PR nº 16)

- Painéis emoji → cargo configuráveis no painel web, com modos normal,
  exclusivo (`unique`: um cargo por vez, sem acumular), binding, verify,
  drop e reversed.

### 2026-12-15 — Documentação de API e guia da VM (PRs nº 14 e 15) — Interno

- Referência completa da API (HTTP, CLI, bot, JSON) com OpenAPI (PR nº 15).
- Guia passo a passo de instalação na VM para iniciante (PR nº 14).

### 2026-12-15 — Painel web de administração (PR nº 13)

- Painel com login Discord (SSO) para configurar a Sophia por servidor,
  incluindo botões de cargo.

### 2026-12-14 — Sophia em qualquer servidor (PR nº 12)

- Convite OAuth2 público e configuração isolada por servidor (`guild_id`):
  cada comunidade tem seus ajustes, sem vazar para outra.

### 2026-12-14 — Sophia online no Gateway (PR nº 11)

- Bot conectado ao Discord em tempo real: presença, comandos e button roles.

### 2026-12-14 — MVP somente leitura (PR nº 10)

- Sincronização de leitura do Discord para arquivo organizado/Dropbox, sem
  escrever nada no servidor.

### 2026-12-14 — Login com Discord (PR nº 9)

- SSO via OAuth2 com sessão segura em cookie assinado; credenciais só por
  variável de ambiente.

### 2026-12-14 — Gerador de embeds, fase 3 (PR nº 8)

- Templates salvos, agendamento local e Components V2 no gerador de embeds.

> PRs nº 1 e nº 23 foram fechados como substituídos (o conteúdo entrou pelos
> PRs nº 6 e nº 24) e por isso não têm entrada própria. O PR nº 31 (telas da
> Rebeca) está em rascunho/revisão e só entra aqui quando mergear.

---

## v0.8.0 — 2026-12-14

Primeiro build completo aprovado pelo Sr. Cléo: Sophia somente leitura +
gerador de embeds via webhook.

- Gerador de embeds (fases 1 e 2): builder com preview ao vivo, botões e
  menus, payload validado e button roles (PR nº 6).
- Documentação estruturada da equipe e Git Flow aprovado (PRs nº 3 e 4).
- Dohko registrado como Tech Leader e aprovador de PRs (PR nº 5).
- Código-fonte importado para o repositório oficial (PR nº 2).
- Build fechado no PR nº 7.

## v0.1.0 — 2026-12-13

- Cliente Python somente leitura da API oficial do Discord: listar
  servidores/canais/mensagens e baixar anexos, saída em JSON.
- CLI `python -m mabgeek_discord`, token só por variável de ambiente.
- Front-end TypeScript com tipos espelhando a saída JSON.
- Testes automatizados sem rede real e esteira de CI inicial.

### 2026-12-17 — Acesso ao banco por perfil documentado (Interno)

- **Interno:** Git e Wiki agora registram quem pode acessar o banco da Sophia por perfil — QA, arquitetos, Tech Leader (TL), sustentação e DBA — em cada ambiente, com aprovação, prazo, emergência e revogação.
- Impacto: ninguém precisa pedir credencial em chat; a infraestrutura provê o acesso aprovado pelo canal seguro, e **nenhuma credencial** fica em documento.
- Detalhe técnico: [database-access-by-role.md](database-access-by-role.md) e Wiki [Acesso-ao-banco-por-perfil](wiki/Acesso-ao-banco-por-perfil.md).

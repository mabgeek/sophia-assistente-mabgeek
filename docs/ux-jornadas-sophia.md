# UX e jornadas da Sophia — base para épicos e estórias

Documento de UX do front-end da Sophia (bot para comunidades no Discord),
escrito para o time — em especial para o Michel criar épicos/estórias no
Trello — a partir das telas implementadas no PR nº 31
(`feature/telas-sophia-frontend`). Complementa
[`frontend-telas-sophia.md`](frontend-telas-sophia.md) (implementação) e o
contrato em `docs/backend-frontend.md` (back-end). Identidade visual
própria da Sophia (mascote corujinha, rosa-choque `#FF42AA`, roxo
`#8B32FF`, ciano `#00D9FF`); referências de terceiros são só inspiração
funcional — nunca copiar marca, personagem, textos ou artes.

## Princípios de UX

1. **Jornada única e óbvia:** página principal → login Discord →
   escolha de servidores → painel do servidor. Sem atalhos que pulem a
   autenticação nem a escolha do servidor.
2. **Login ≠ convite:** "Entrar com Discord" só autentica
   (`identify guilds`); convidar a Sophia é fluxo separado, pós-login.
3. **Menu × Funcionalidade × Subfuncionalidade:** tudo que aparece no
   menu lateral segue perfil/permissão por `guild_id`; escrita exige
   gestão, módulo implementado e sessão válida (401/403 = somente
   leitura, com o motivo visível).
4. **Honestidade de estado:** sem back-end, modo demonstração sinalizado
   (dados de exemplo, só em memória); com back-end e sem endpoint,
   estado vazio honesto/"em breve" desabilitado. Nunca dado fictício
   como real, nunca endpoint inventado.
5. **Nada em storage local:** sessão/estado/formulário nunca em
   `localStorage`/`sessionStorage`; o servidor é a fonte da verdade e o
   não salvo é perdido.
6. **Acessibilidade e i18n:** botões reais, foco visível, `aria-current`,
   modais com prisão de foco/Esc/retorno, contraste, mobile sem
   overflow, `prefers-reduced-motion`, PT-BR/EN/ES em todas as telas.

## Perfis e RBAC (resumo)

| Perfil | Como é calculado | Pode escrever |
| --- | --- | --- |
| Dono | `owner` do servidor | Tudo, inclusive Premium/cobrança |
| Administrador | bit Administrator | Gestão completa, exceto cobrança |
| Gerenciar servidor | bit Manage Guild + `can_manage` | Gestão do servidor |
| Moderador | permissão de moderação (matriz) | Moderação/punições, leitura de auditoria |
| Membro | demais | Só leitura da conta/visão geral |

Matriz completa perfil × funcionalidade na tela **Permissões**
(`PERMISSION_MATRIX` em `frontend/src/panels.ts`).

## Jornadas

### 1. Página principal pública

- **Objetivo:** apresentar a Sophia e converter para login/convite.
- **Fluxo:** hero ilustrada com slogan → 3 botões centrais (rosa
  **Convidar a Sophia**, verde **Saiba mais**, roxo **Painel de
  controle**) → funcionalidades → comandos com busca → Premium para
  Servidores → suporte. Barra superior: idioma PT-BR/EN/ES, tema
  claro/escuro e **Entrar com Discord** no canto superior direito.
- **Estados:** deslogado (botão de login), logado (chip do usuário com
  avatar/nome/perfil), demonstração sinalizada sem back-end.
- **Aceite:** título "Sophia" inteiro sem corte (desktop/mobile);
  Painel de controle deslogado pede login antes de qualquer painel.

### 2. Login, autorização, sessão e logout

- **Fluxo:** Entrar com Discord → tela oficial de autorização do
  Discord (escopos só `identify guilds`; `email`/`bot` recusados) →
  callback abre sessão persistente rolante de 7 dias (cookie HttpOnly,
  CSRF nas escritas) → escolha de servidores. No demo, tela simulada de
  autorização (Cancelar/Autorizar, conta `voce#0001`).
- **Sessão:** chip no topo mostra usuário + perfil no servidor e abre a
  sessão do portal (escopos, validade, permissões por `guild_id`).
- **Logout:** Sair (menu da conta) → `POST /auth/logout` com CSRF →
  limpa usuário/perfil/permissões/CSRF em memória → página principal;
  voltar exige **toda a jornada de novo**. Sessão perdida (401) usa a
  mesma limpeza, com aviso de sessão expirada.
- **Aceite:** front nunca cria sessão de `?code=`, nunca guarda token;
  revogar/expirar não apaga configurações salvas.

### 3. Escolha de servidores (Painel de Usuário)

- **Fluxo:** banner da Casa da Sophia + onboarding → contagem
  configuráveis/total → cards em 2 colunas (ícone, nome, papel
  Dono/Administrador, status da Sophia, estrela de favorito, botão
  Configurar ou Convidar) → clicar abre o painel daquele servidor.
- **Favoritos:** estrela salva a lista completa no servidor
  (`favorite_guild_ids`, CSRF, recarrega para validar); favoritos
  primeiro; sem persistência local paralela.
- **Aceite:** servidor sem a Sophia oferece convite separado, nunca
  mistura com login.

### 4. Painel do servidor

- **Estrutura:** barra lateral esquerda fixa; funcionalidade clicada
  abre à direita sem sair do painel.
- **Cabeçalho:** ícone grande do servidor (ou iniciais), nome, perfil,
  status, **Voltar ao Painel de Usuário** e trocar servidor.
- **Itens:** Visão geral; Premium para Servidores; Registro de
  Auditoria; Parceiros da Sophia; Baú de Estrelas; **COMANDOS**
  (Comandos da Sophia, por Prefixo, Canais de Comandos,
  Personalizados); **COMUNIDADE** (Mensagens de Entrada/Saída,
  Autorole, Contador de Membros, Permissões); **Gestão** (Moderação,
  Suporte, Conteúdo, Voz, Experiência, Alertas Sociais, Eventos da
  Sophia, Loja de Bugigangas, Conta); seções da conta (Sua conta,
  Estrelas, Personalização, Conta e comunidade).
- **Rodapé:** cartão arredondado com avatar/nome/@usuário à esquerda
  (abre a sessão) e botão **Tema** à direita; **Sair** no menu da conta.
- **Visão geral à direita:** orientação para usar o menu lateral,
  ilustração da corujinha e resumo real do servidor quando há back-end.
- **Aceite:** sem duplicar módulos; item de escrita sem permissão/
  endpoint aparece desabilitado com o motivo; subfuncionalidades de
  leitura/escrita filtradas pelo perfil.

### 5. Premium para Servidores (valores vigentes)

- **Valores:** Básico **R$ 34,99/mês** e Completo **RECOMENDADO
  R$ 59,99/mês**; anual **-20%** calculado (Básico R$ 27,99/mês,
  R$ 335,90/ano; Completo R$ 47,99/mês, R$ 575,90/ano). Tabela oficial
  definida pelo Sr. Cléo em 2026-12-16, substituindo o valor anterior
  (R$ 29,90/mês ou 12× R$ 25,90); página principal com os mesmos valores.
- **Tela:** "Nós aceitamos" Pix, crédito, débito e boleto; alternância
  Mensal/Anual -20%; tabela Recurso × Grátis/Básico/Completo (canais
  sociais, acompanhamentos Twitch, contadores, badge, cargos Level Up,
  comandos personalizados, multiplicador diária, drops, dias sem
  taxas); ativar chave com validade; insígnia personalizada com prévia;
  benefícios ativos (multiplicador daily, drops, dias sem taxas).
- **Estados:** compra é demonstração sem cobrança; com back-end,
  assinatura/chave "em breve" até checkout/endpoint; só o dono gerencia
  Premium. Catálogo do back-end precisa acompanhar os novos valores.
- **Aceite:** nenhum valor antigo no front; anual sempre calculado do
  mensal (testado).

### 6. Registro de Auditoria

- **Tela:** eventos quem/ação/alvo/data/módulo, busca, filtro por
  módulo, detalhe expansível e **exportar CSV** do que está na tela.
- **Dados:** reais do módulo `registros` (últimos 50); demo sinalizado
  com exemplos. Somente leitura para todos os perfis com acesso.
- **Aceite:** exportar baixa só o filtrado; nenhum evento inventado
  como real.

### 7. Parceiros da Sophia e Baú de Estrelas

- **Parceiros:** comunidades parceiras (demo com exemplos sinalizados;
  real aguarda endpoint, estado vazio honesto).
- **Baú de Estrelas** (equivalente próprio do loot): saldo de Estrelas
  e resgate de recompensa uma vez ao dia no demo; escrita exige gestão.
- **Aceite:** sem copiar nomes/mecânicas de terceiros; moeda é Estrelas.

### 8. COMANDOS

- **Comandos da Sophia:** catálogo detalhado com introdução da Sophia de
  Bolso, atalhos de categoria (Discord/Moderação/Comunidade/Suporte/
  Diversão/Conteúdo/Experiência/Geral/Menus de contexto), busca por nome,
  descrição e sinônimos, e cards com slash, descrição, sinônimos com o
  prefixo do servidor, selo Sophia de Bolso e toggle por `guild_id`
  (demo em memória; real somente leitura até endpoint, com motivo por
  perfil/401/403). Inclui `/sophia …`, `/webhook …`, `/user …`,
  `/expressions …`, `/servidor …`, `/emoji info`, `/convite info`,
  `/verificarmensagem …`, `/notificarmensagem`, menus de contexto e a
  categoria **Moderação** completa (`/baninfo`, `/painel`, `/limpar`,
  `/modlog`, `/ban`, `/kick`, `/warn`, `/mute`, `/unban`, `/unmute`,
  `/unwarn`, `/warnlist`, `/lock`) e **Diversão** (`/evento …`,
  `/dancadascadeiras`, `/ship`, `/rolar`, `/girarmoeda`, `/oraculo`,
  `/cancelar`, `/jogosvorazes`, `/invocar`, `/jankenpon`,
  `/avaliar waifu|husbando`, `/texto maiusculo|minusculo|zombar|qualidade`).
- **Comandos por Prefixo:** prefixo configurável com prévia ao vivo
  (`s!ajuda`); comandos de barra continuam funcionando.
- **Canais de Comandos:** permitir/bloquear por canal.
- **Comandos Personalizados:** CRUD completo com limite do plano
  (Grátis 5, Básico 50, Completo ilimitado) e aviso ao atingir.
- **Aceite:** escrita só com gestão no `guild_id`; limite bloqueia
  criação e sugere Premium sem travar a leitura.

### 9. COMUNIDADE

- **Mensagens de Entrada/Saída:** canais de entrada/saída, variáveis
  `{usuario}`/`{servidor}`/`{total}`, prévia ao vivo; com back-end,
  boas-vindas/despedida reais via config por `guild_id`.
- **Autorole:** cargos automáticos ao entrar, com delay em segundos;
  convive com cargos por reação/botões (modo `unique` exclusivo).
- **Contador de Membros:** canal + modelo `{total}` com prévia e
  limite do plano (Grátis 1, Básico 5, Completo ilimitado).
- **Permissões:** matriz perfil × funcionalidade
  (dono/admin/moderador/membro), leitura; escrita segue RBAC do
  servidor.
- **Aceite:** prévia sempre reflete o modelo; salvar exige gestão+CSRF.

### 10. MODERAÇÃO

- **Painéis:** bloqueador de convites, canais armadilha (ação ao
  postar), registro de punições, punições/avisos (membro, tipo,
  motivo), motivos predefinidos com CRUD e registro de eventos
  (detalhe na Auditoria). Filtros antispam/links/palavras.
- **RBAC:** moderador pode punir e ler registros; configurar painéis
  exige gestão. Sem endpoint: demo funcional em memória ou painéis
  desabilitados honestos.
- **Aceite:** toda punição gera registro; motivo vem da lista
  predefinida ou é criado antes.

### 11. EXPERIÊNCIA (XP texto + call unificados)

- **Tela:** XP por mensagens e **XP em call** na mesma jornada;
  recompensas de cargos por nível com limite do plano (Grátis 5,
  Básico 25, Completo ilimitado); bônus/multiplicadores (call, cargo);
  bloqueios de canais/cargos; mensagem ao subir de nível com variáveis
  e prévia; **resetar XP com confirmação forte** (digitar RESETAR).
- **Aceite:** reset nunca é um clique só; prévia da mensagem de nível
  ao vivo; escrita só com gestão.

### 12. ALERTAS SOCIAIS (YouTube/Twitch/Bluesky)

- **Fluxo:** adicionar conta (plataforma, conta, canal de destino,
  mensagem com `{conta}`/`{titulo}`/`{link}` e prévia) → ativar/
  desativar por conta → limite do plano (Grátis 1, Básico 5, Completo
  ilimitado).
- **Aceite:** prévia antes de salvar; limite bloqueia nova conta com
  aviso de Premium.

### 13. SOPHIA no servidor: eventos e Loja de Bugigangas

- **Eventos da Sophia:** reações a mensagens (emojis), responder a
  menções, drops de Estrelas com canal, frequência e valor.
- **Loja de Bugigangas:** itens compráveis com **Sonhos**, saldo
  visível, item comprado marcado, saldo insuficiente bloqueia.
- **Aceite:** compra demo sem moeda real; drops configuráveis por
  canal/frequência.

### 14. Conta, dispositivos e sessões

- **Sua conta:** Seus servidores, Premium pessoal, Sophia de Bolso,
  **Dispositivos e sessões**, Sair.
- **Dispositivos e sessões** (contrato PR nº 36): lista real via
  `GET /api/frontend/sessions` (bootstrap já traz `sessions`), sessão
  atual destacada, último uso e expiração rolante de 7 dias; revogar
  uma (`DELETE .../<id>`) e encerrar outras/todas
  (`POST .../revoke-all`, `keep_current`) com **confirmação** e CSRF;
  revogar a atual exige nova jornada; 401 = sessão expirada.
- **Aceite:** referência opaca nunca expõe token; revogar não apaga
  configurações salvas; demo com lista de exemplo em memória.

## Estados globais e erros

| Estado | Comportamento |
| --- | --- |
| Carregando | "Carregando dados do servidor…" sem travar o menu |
| 401 sem sessão/expirada | Limpa sessão, página pública + login, aviso |
| 403 sem permissão | Somente leitura com motivo, sem tentar escrever |
| Módulo sem back-end | `data: null` → estado vazio honesto/"em breve" |
| Demo sinalizado | Banner de demonstração, tudo só em memória |
| Limite do plano | Bloqueia criação, mostra uso/limite e caminho Premium |
| Confirmação destrutiva | Revogar sessão, resetar XP (RESETAR), sair |

## Critérios de aceite gerais (para épicos/estórias)

1. Jornada completa testável: principal → login → servidores → painel
   → funcionalidade → sair → login de novo.
2. Cada tela declara: objetivo, fluxo, estados (vazio/erro/demo/real),
   RBAC de leitura/escrita e limite de plano quando houver.
3. Escrita sempre com gestão no `guild_id` + CSRF; 401/403 somente
   leitura com motivo; nenhum endpoint inventado.
4. i18n PT-BR/EN/ES e acessibilidade cobrem a tela nova (teclado,
   foco, ARIA, mobile, tema escuro).
5. Testes da lógica pura (filtros, limites, preços, navegação por
   perfil) e documentação atualizada na mesma entrega.
6. Valores comerciais só mudam com registro explícito da mudança
   (antes/depois) nesta doc e na principal.

## Pendências conhecidas (back-end)

- Endpoints de Moderação, Suporte, Conteúdo e Voz (núcleo vendável de
  janeiro de 2027) e das seções novas (parceiros, baú, prefixo, canais,
  personalizados, contador, experiência, alertas, eventos, loja,
  chave Premium/checkout).
- Catálogo de planos do back-end com os valores novos
  (34,99/59,99, anual -20%).
- Artes finais da mascote; ambiente em nuvem/domínio
  (`dash.sophia.com.br`) pendente de infraestrutura.

> Especificação de UX de todo o projeto: [`especificacao-ux-sophia.md`](especificacao-ux-sophia.md).

## Jornada — Mensagens de Entrada/Saída e Editor de Mensagem

1. Painel do servidor → Comunidade → **Mensagens de Entrada/Saída**.
2. Ligar entrada, escolher canal, definir segundos para deletar
   (0 = nunca) e clicar **Editar** na prévia; idem saída (canal
   próprio) e DM de boas-vindas.
3. No **Editor de Mensagem**: partir de template (com confirmação de
   substituição), importar embed em JSON, alternar visual/JSON e
   vertical/horizontal, formatar JSON, escolher Modo Básico ou
   Components V2, montar embeds/fields/botões, conferir placeholders
   na tabela e na prévia ao vivo, **Testar Mensagem** e salvar.
4. Estados: demo sinalizado salva em memória por `guild_id`; real
   persiste canal/ligar/título/descrição/cor/imagem pelo contrato
   existente e marca deletar-após/DM/fields/botões/Components V2 como
   aguardando endpoint; sem gestão ou 401/403, somente leitura com
   motivo. Erros de validação/JSON aparecem no editor sem perder o
   rascunho.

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

## Jornada — Testar comando e montar cargos por reação (2026-12-16)

1. Em **Comandos da Sophia**, conferir prefixo real e liga/desliga
   geral do servidor; digitar `/sophia ping` ou `<prefixo>ping` em
   **Testar um comando** (ou **Testar comando** no card) e ler a
   resposta simulada — disponível, desativado ou aguardando bot.
2. Em **Comunidade · Cargos por reação**, criar painel com título,
   descrição, canal, modo `unique` e pares emoji → cargo; conferir a
   prévia, clicar nas reações para simular como membro (troca exclusiva
   de cargo), salvar e publicar. Editar reabre o painel no formulário.
3. Aceite: nenhum estado fictício como real; toggle por comando e
   excluir painel real mostram o motivo enquanto aguardam endpoint.

### Atualização PR nº 39 (2026-12-16)

Comandos reais do bot aparecem primeiro com estado do servidor;
catálogo amplo é planejado. Embed está entregue no bot (teste real
pendente). Canais de Comandos define o canal único de menção/ajuda
(anti-spam); cargos por reação podem ser excluídos no painel real.

# Especificação de UX — Sophia (bot para comunidades no Discord)

> **Documento normativo de experiência do usuário** do portal Sophia Bot
> (MAB GEEK). Consolida visão, personas, princípios, identidade visual,
> arquitetura de informação, jornadas, telas, componentes, estados,
> sessão/RBAC, Premium, acessibilidade, internacionalização, responsivo,
> tema, microcopy, métricas e critérios de aceite.
>
> **Fontes:** [`ux-jornadas-sophia.md`](ux-jornadas-sophia.md) (jornadas e
> base para épicos/estórias), [`frontend-telas-sophia.md`](frontend-telas-sophia.md)
> (implementação, matriz comparativa e histórico), contrato
> `docs/backend-frontend.md` e telas do PR nº 31
> (`feature/telas-sophia-frontend`), aprovadas pelo Sr. Cléo em 2026-12-16.
> Em caso de divergência, vale esta especificação para UX e o contrato do
> back-end para API; divergências devem ser registradas e corrigidas nos
> dois documentos na mesma entrega.
>
> **Artefatos de design** (originais da Sophia, sem imagens de terceiros):
> [`artefatos/identidade-visual.webp`](artefatos/identidade-visual.webp),
> [`artefatos/pagina-principal.webp`](artefatos/pagina-principal.webp) e
> [`artefatos/painel-cargos-por-reacao.webp`](artefatos/painel-cargos-por-reacao.webp),
> com índice em [`artefatos/README.md`](artefatos/README.md). Referências
> externas (ex.: Loritta) são apenas inspiração funcional/UX — nunca copiar
> marca, personagem, textos, artes ou valores sem decisão registrada.

---

## 1. Visão do produto

A Sophia é uma **plataforma para comunidades no Discord** que tira o
trabalho manual e repetitivo da administração de servidores: mensagens
formatadas, cargos, moderação, suporte, conteúdo, voz, registros e rotina
da comunidade, configuráveis por um painel web ilustrado e fácil de usar.

- **Primeira usuária e laboratório:** MAB GEEK. Tudo nasce pronto para
  outras comunidades, com configuração e dados **isolados por servidor**
  (`guild_id`).
- **Slogan:** “Sua comunidade no Discord, organizada com sabedoria!”
- **Promessa de UX:** qualquer administrador entende em menos de um minuto
  onde está, o que pode fazer naquele servidor e qual é o próximo passo —
  sem manual, sem medo de quebrar algo e sem perder configurações.
- **Pilares:** comunicação sem esforço; membros no controle e moderação no
  comando; memória organizada; confiável/segura por padrão; pronta para
  crescer sem recomeçar.
- **Meta comercial registrada:** núcleo vendável pronto para começar a
  vender no **final de janeiro de 2027** (moderação/suporte/conteúdo/voz
  como núcleo, com o painel completo como vitrine), em etapas semanais.
- **Modelo comercial vigente:** Premium para Servidores **Básico
  R$ 34,99/mês** e **Completo R$ 59,99/mês** (anual −20%), ver §10.

### 1.1 O que a UX não é

- Não é um clone visual de outro bot: identidade, mascote, textos e
  mecânicas são próprios (Estrelas, Sonhos, Baú de Estrelas).
- Não é um painel “só para técnicos”: nada de jargão de API na interface;
  erros explicam o que aconteceu e o que fazer.
- Não inventa dados: sem back-end é demonstração sinalizada; com back-end
  e sem endpoint é estado vazio honesto.

## 2. Personas e perfis de uso

| Persona | Quem é | Objetivo principal | Dores que a UX resolve |
| --- | --- | --- | --- |
| **Dona/o do servidor** | Criou a comunidade; paga o Premium | Crescer e organizar sem trabalho manual; ver valor do plano | Configuração espalhada em comandos; medo de delegar |
| **Administrador/a** | Gestão completa delegada | Configurar tudo com segurança e auditar mudanças | Não saber quem mudou o quê; permissões confusas |
| **Gerenciar servidor** | Gestão operacional | Rotina: boas-vindas, cargos, conteúdo, alertas | Tarefas repetitivas; prévia do que o membro verá |
| **Moderador/a** | Cuida da convivência | Punir com registro, motivos consistentes, rápido | Punição sem histórico; critério diferente por pessoa |
| **Membro** | Participa da comunidade | Perfil, recompensas, personalização, conta | Não entender saldo/nível; conta sem controle de sessões |
| **Visitante** | Ainda não usa a Sophia | Entender o valor e convidar/entrar | Não saber por onde começar; medo de “instalar algo” |

Personas orientam prioridade e microcopy; **permissão real** é sempre o
perfil calculado por `guild_id` (§8), nunca a persona declarada.

## 3. Princípios de UX (normativos)

1. **Jornada única e óbvia:** página principal → Entrar com Discord →
   autorização → sessão → escolha de servidores → painel do servidor.
   Nenhum atalho pula autenticação ou escolha do servidor.
2. **Login ≠ convite:** “Entrar com Discord” só autentica
   (`identify guilds`); convidar a Sophia é fluxo separado, pós-login,
   dentro de Servidores.
3. **Menu × Funcionalidade × Subfuncionalidade:** o que aparece e o que
   pode ser editado segue perfil/permissão por `guild_id`; escrita exige
   gestão, módulo implementado e sessão válida.
4. **Identidade do perfil logado:** avatar, nome, @usuário, perfil e
   presença vêm da sessão em todos os lugares (topo, menu da conta,
   rodapé do menu, servidores, painéis). Nunca avatar da Sophia como
   usuário, nunca dado genérico fixo com sessão ativa.
5. **Honestidade de estado:** demo sinalizado, vazio honesto, “em breve”
   desabilitado com motivo; nunca métrica fictícia como real, nunca
   endpoint inventado.
6. **Nada em storage local:** sessão/estado/formulário nunca em
   `localStorage`/`sessionStorage`; servidor é a fonte da verdade; o não
   salvo é perdido e isso é comunicado quando relevante.
7. **Prévia antes de publicar:** mensagens, embeds, contadores, alertas e
   insígnias mostram como o membro verá, com variáveis resolvidas.
8. **Confirmação proporcional ao risco:** ações destrutivas/irreversíveis
   (sair, revogar sessão, resetar XP) exigem confirmação; reset de XP
   exige digitar `RESETAR`.
9. **Acessível e multilíngue por padrão:** teclado, foco visível, ARIA,
   contraste, mobile sem overflow, PT-BR/EN/ES e tema claro/escuro em
   toda tela nova (§11–§13).
10. **Documentar na mesma entrega:** tela nova só está pronta com UX,
    estados, RBAC, testes e documentação atualizados.

## 4. Identidade visual

Direção aprovada: **bem chamativa, ilustrada e jovem**, no espírito dos
sites de bots populares, com mascote e marca originais.

![Identidade visual da Sophia](artefatos/identidade-visual.webp)

- **Mascote Sophia:** garota anime de cabelo longo violeta com mechas
  ciano, presilha de coruja (sabedoria = *sophia*), headset geek e roupa
  colorida roxo/rosa/ciano. Avatar do bot = rosto da mascote. Artes
  finais substituem emojis/ilustrações de referência quando aprovadas.
- **Paleta:**
  - Rosa-choque `#FF42AA` (ação de convite/destaque)
  - Roxo principal `#8B32FF` (marca, Painel de controle)
  - Ciano neon `#00D9FF` (links, realces, seção ativa)
  - Rosa suave `#FF8DDD` (apoio/ilustração)
  - Roxo profundo `#2A0A5E` (menus/textos no tema claro)
  - Verde apenas para sucesso/“Saiba mais”/comprar; amarelo/laranja não
    são cores de ação primária (botões laranja removidos a pedido).
- **Tipografia:** títulos arredondados/divertidos (**Baloo 2**), texto
  legível (**Nunito**). Nome “Sophia” nunca cortado: caixa do título com
  altura de linha e respiro lateral em desktop e celular.
- **Tom visual:** ilustrado, com gradientes rosa→roxo→ciano, cartões
  arredondados, sombras suaves e selos (“NOVO!”, “RECOMENDADO”, “DEMO”).
- **Tema escuro:** fundo azul-marinho/roxo profundo, texto claro, mesmos
  acentos; contraste reforçado nos dois temas (§13).

![Página principal da Sophia](artefatos/pagina-principal.webp)

![Painel — cargos por reação](artefatos/painel-cargos-por-reacao.webp)

## 5. Arquitetura de informação

### 5.1 Mapa do portal

```text
Página principal pública
├─ Início · Funcionalidades · Comandos · Planos/Premium · Suporte
├─ [Convidar a Sophia]  [Saiba mais]  [Painel de controle]
└─ Entrar com Discord (topo direito) · Idioma · Tema
        │ autorização OAuth (identify guilds)
        ▼
Sessão do portal (usuário · perfil · permissões)
        ▼
Escolha de servidores (Painel de Usuário)
├─ Casa da Sophia + onboarding
├─ Servidores configuráveis (favoritos primeiro) → Configurar
├─ Servidores sem a Sophia → Convidar (fluxo separado)
└─ Conta: Seus Servidores · Premium Pessoal · Sophia de Bolso ·
   Sonhos · Personalização · Miscelânea · Dispositivos e sessões · Sair
        ▼
Painel do servidor (menu lateral esquerdo → funcionalidade à direita)
├─ Visão geral · Premium para Servidores · Registro de Auditoria ·
│  Parceiros da Sophia · Baú de Estrelas
├─ COMANDOS: da Sophia · por Prefixo · Canais · Personalizados
├─ COMUNIDADE: Entrada/Saída · Autorole · Contador · Permissões
├─ MODERAÇÃO: Convites · Armadilha · Punições · Avisos · Motivos · Eventos
├─ EXPERIÊNCIA: XP texto · XP em call · Recompensas · Bônus ·
│  Bloqueios · Mensagem de nível · Resetar XP
├─ ALERTAS SOCIAIS: YouTube · Twitch · Bluesky
├─ SOPHIA: Eventos de Reações · Loja de Bugigangas
├─ PREMIUM: Keys · Insígnia · Multiplicador Daily · Drops · Dias sem Taxas
├─ GESTÃO: Suporte · Conteúdo · Voz · Registros · Conta e plano
└─ Rodapé: avatar/nome/@usuário do perfil logado + Tema (Sair na conta)
```

### 5.2 Regras de navegação

- Menu lateral **fixo à esquerda**; funcionalidade clicada abre **à
  direita**, sem sair do painel nem recarregar a jornada.
- **Voltar ao Painel de Usuário** sempre visível no painel do servidor;
  trocar de servidor volta à escolha (nunca troca “por baixo”).
- Breadcrumb/estado do módulo persistidos no servidor quando há back-end.
- Item sem permissão de leitura não aparece; item legível sem escrita
  aparece desabilitado/somente leitura **com o motivo**.
- Sem duplicar módulos em seções diferentes; Gestão agrupa o que não tem
  seção própria.

## 6. Jornadas completas

Resumo normativo; detalhe passo a passo em
[`ux-jornadas-sophia.md`](ux-jornadas-sophia.md).

| # | Jornada | Entrada → saída | Regra crítica |
| --- | --- | --- | --- |
| 1 | Página principal | Visitante → login ou convite | 3 botões; Painel exige login |
| 2 | Login/sessão/logout | Entrar → autorizar → sessão → servidores; Sair → principal | Escopos `identify guilds`; Sair exige jornada inteira de novo |
| 3 | Escolha de servidores | Cards/favoritos → Configurar ou Convidar | Favorito persistido no servidor |
| 4 | Painel do servidor | Menu esquerdo → funcionalidade direita | RBAC por `guild_id` |
| 5 | Premium para Servidores | Planos → comprar/ativar chave | 34,99/59,99; dono gerencia |
| 6 | Registro de Auditoria | Filtrar → detalhe → exportar CSV | Somente leitura |
| 7 | Parceiros e Baú de Estrelas | Ver parceiros; resgatar recompensa | Moeda própria, demo sinalizado |
| 8 | Comandos | Catálogo/prefixo/canais/personalizados | Limite de plano nos personalizados |
| 9 | Comunidade | Entrada/saída, autorole, contador, permissões | Prévia ao vivo |
| 10 | Moderação | Configurar, punir, registrar | Toda punição gera registro |
| 11 | Experiência XP | Texto + call, recompensas, reset | Reset com `RESETAR` |
| 12 | Alertas sociais | Conta → destino → prévia → ativar | Limite de plano |
| 13 | Eventos e Loja | Drops/reações; comprar com Sonhos | Sem moeda real no demo |
| 14 | Conta e sessões | Perfil, dispositivos, revogar, sair | Revogar atual = nova jornada |

### 6.1 Jornada-mãe (aceite ponta a ponta)

Principal deslogado → **Painel de controle** → tela de autorização do
Discord → **Autorizar** → sessão criada (chip com avatar/nome/perfil) →
**Escolha um servidor** → **Configurar** → painel do servidor → abrir uma
funcionalidade à direita → **Voltar ao Painel de Usuário** → **Sair** →
principal deslogado → repetir exige login e escolha de novo.
Cancelar a autorização mantém deslogado, sem sessão parcial.


## 7. Telas, componentes e estados

### 7.1 Inventário de telas

| Tela | Objetivo | Componentes-chave |
| --- | --- | --- |
| Página principal | Converter visitante | Barra superior, hero ilustrada, 3 botões, funcionalidades, busca de comandos, Premium, suporte |
| Autorização Discord | Consentimento claro | App, conta conectada, permissões, redirecionamento, política/termos, Cancelar/Autorizar |
| Escolha de servidores | Escolher contexto | Banner Casa da Sophia, contagem, cards 2 colunas, favorito, Configurar/Convidar |
| Onboarding Casa da Sophia | Primeira entrada guiada | Convite, conectar contas, avisos, regras obrigatórias, boas-vindas com links |
| Painel/Visão geral | Orientar e resumir | Cabeçalho do servidor, menu, cards de seção, métricas reais ou vazio honesto |
| Premium para Servidores | Vender/gerenciar plano | Pagamentos, Mensal/Anual, cards de plano, tabela comparativa, chave |
| Auditoria | Confiança e rastreio | Busca, filtro, lista, detalhe expansível, exportar CSV |
| Comandos | Controlar comandos | Catálogo, prefixo+prévia, canais, CRUD personalizados |
| Comunidade | Recepção e cargos | Entrada/saída+prévia, autorole, contador, matriz de permissões, cargos por reação |
| Moderação | Convivência segura | Bloqueadores, armadilha, punições/avisos, motivos, eventos |
| Experiência | Engajamento | XP texto/call, recompensas, bônus, bloqueios, nível, reset |
| Alertas sociais | Conteúdo externo | Contas YouTube/Twitch/Bluesky, destino, prévia, limite |
| Eventos/Loja | Diversão da comunidade | Drops/reações, itens em Sonhos, saldo |
| Premium do servidor | Benefícios ativos | Keys, insígnia+prévia, daily, drops, dias sem taxas |
| Conta | Controle pessoal | Servidores, Premium pessoal, Bolso, Sonhos, Personalização, Miscelânea |
| Dispositivos e sessões | Segurança da conta | Lista, sessão atual, revogar/encerrar outras, confirmação |
| Suporte/Conteúdo/Voz | Núcleo vendável | Tickets, mensagem programada+prévia, canais de voz (UI pronta p/ API) |

### 7.2 Componentes do sistema de design

- **Botões:** primário roxo, convite rosa, sucesso/comprar verde, neutro
  de superfície, destrutivo com confirmação. Altura consistente, rótulo
  traduzido e nome acessível; nunca só ícone sem rótulo/aria.
- **Barra superior:** logo, menus, idioma (PT-BR/EN/ES), tema e conta
  alinhados; deslogado mostra **Entrar com Discord** (EN: *Login with
  Discord*; ES: *Iniciar sesión con Discord*), nunca “LOGIN” solto.
- **Chip/menu da conta:** avatar do perfil logado, nome, perfil ·
  Discord, presença; menu com sessão, Painel de controle, Página
  principal e **Sair**.
- **Card de servidor:** ícone/gradiente, nome, papel, status da Sophia,
  estrela de favorito (aria-pressed), Configurar/Convidar/Sem acesso.
- **Menu lateral:** seções em caixa alta ciano, item ativo destacado,
  selos NOVO!/em breve, subfuncionalidades leitura 👁️/escrita ✏️ quando
  aplicável, rodapé em cartão arredondado (identidade à esquerda, Tema
  à direita sem sobrepor texto).
- **Formulários:** rótulo sempre visível, ajuda com variáveis
  (`{usuario}`, `{servidor}`, `{total}`, `{conta}`, `{titulo}`,
  `{link}`), prévia ao vivo, erro junto ao campo, salvar com estado
  salvando/salvo/erro.
- **Tabelas:** cabeçalho com `scope="col"`, rolagem horizontal contida no
  celular, coluna recomendada destacada (Premium Completo).
- **Modais:** foco inicial, prisão de foco, Esc fecha, retorno de foco,
  título e ação primária claros.
- **Banner demo:** visível sempre que dados forem de exemplo: “Modo
  demonstração — dados de exemplo, sem acesso real ao Discord”.

### 7.3 Estados globais (toda tela declara os seus)

| Estado | Comportamento exigido |
| --- | --- |
| Carregando | Indicador sem travar menu; sem piscar dado fictício |
| Vazio | Explica por que está vazio e o próximo passo |
| Erro de rede/servidor | Mensagem humana, tentar de novo, sem perder o digitado em memória |
| 401 sem sessão/expirada | Limpa sessão, página pública + login, aviso de expiração |
| 403 sem permissão | Somente leitura com motivo; não tenta escrever |
| Módulo sem back-end | `data: null` → vazio honesto/“em breve” desabilitado |
| Demo sinalizado | Banner demo; tudo só em memória; Sair limpa |
| Limite do plano | Uso/limite visível, bloqueia criação, caminho Premium |
| Sucesso | Confirmação breve e estado recarregado do servidor |
| Destrutivo | Confirmação proporcional; XP exige `RESETAR` |

## 8. Sessão, perfil e RBAC — Menu × Funcionalidade × Subfuncionalidade

### 8.1 Autenticação e sessão do portal

- Login real: `GET /auth/discord/login` same-origin → tela **oficial**
  do Discord → callback abre sessão persistente rolante de **7 dias**
  (cookie HttpOnly; CSRF em toda escrita). Front nunca cria sessão de
  `?code=`, nunca guarda token, sem token no proxy.
- Escopos do contrato: somente **`identify guilds`** (`identify` =
  usuário/avatar; `guilds` = servidores + RBAC). `email`/`bot` são
  recusados pelo back-end; divergência documentada, não pedir escopo
  extra sem mudança de contrato.
- Demo: tela simulada no mesmo espírito (conta demo com avatar próprio e
  selo DEMO, Cancelar/Autorizar), sem senha e sem acesso real.
- Sessão visível: chip no topo e cartão de sessão com usuário, escopos,
  validade, servidor, perfil e permissões pelos bits do Discord cruzados
  com `can_manage`.
- **Sair:** `POST /auth/logout` com CSRF revoga no servidor; front limpa
  usuário/perfil/permissões/CSRF/favoritos/servidor/módulo em memória.
  Voltar exige **toda a jornada**. 401 usa a mesma limpeza.
- **Dispositivos/sessões:** `GET /api/frontend/sessions`, revogar uma e
  encerrar outras/todas (`keep_current`) com confirmação e CSRF; sessão
  atual destacada; referência opaca nunca expõe token; revogar não apaga
  configurações salvas.

### 8.2 Perfis por servidor

| Perfil | Cálculo | Escrita |
| --- | --- | --- |
| Dono | `owner` | Tudo, inclusive Premium/cobrança |
| Administrador | bit Administrator | Gestão completa, exceto cobrança |
| Gerenciar servidor | Manage Guild + `can_manage` | Gestão do servidor |
| Moderador | permissão de moderação (matriz) | Moderação/punições; auditoria leitura |
| Membro | demais | Conta e leitura permitida |

### 8.3 Regras de menu/subfuncionalidade

- Leitura 👁️ e escrita ✏️ são subfuncionalidades distintas por módulo.
- Escrita só com **gestão no `guild_id` + módulo implementado + fora de
  somente leitura**; caso contrário desabilitada com o motivo.
- Módulo fora do perfil não chama a API e abre somente leitura explicando
  o RBAC. Premium do servidor é do dono.
- Matriz perfil × funcionalidade é exibida na tela **Permissões** e é a
  mesma fonte da lógica (`PERMISSION_MATRIX`).

## 9. Funcionalidades por seção (regras de UX)

- **Visão geral:** orienta pelo menu, resume o servidor com dados reais;
  sem dado, vazio honesto — nunca métrica inventada.
- **Cargos por reação:** embed única, escolha exclusiva no modo `unique`
  (escolher um remove os outros), emoji/cor, canal de publicação, prévia
  do embed, salvar/publicar com canais/cargos reais quando houver API.
- **Comandos:** catálogo detalhado com atalhos de categoria, busca por
  nome/descrição/sinônimos, cards slash + descrição + sinônimos com o
  prefixo do servidor + selo Sophia de Bolso + toggle por `guild_id`
  (demo em memória; real somente leitura até endpoint, RBAC com motivo).
  Categoria Moderação completa: `/baninfo`, `/painel`, `/limpar`,
  `/modlog`, `/ban`, `/kick`, `/warn`, `/mute`, `/unban`, `/unmute`,
  `/unwarn`, `/warnlist` e `/lock`, e categoria Diversão (`/evento …`,
  `/dancadascadeiras`, `/ship`, `/rolar`, `/girarmoeda`, `/oraculo`,
  `/cancelar`, `/jogosvorazes`, `/invocar`, `/jankenpon`,
  `/avaliar waifu|husbando`, `/texto …`), com sinônimos e toggle por
  servidor;
  prefixo
  com prévia (`s!ajuda`) sem quebrar barra; canais permitir/bloquear;
  personalizados CRUD com limite (Grátis 5, Básico 50, Completo
  ilimitado na UI atual; tabela Premium é a referência comercial).
- **Comunidade:** entrada/saída com variáveis e prévia; autorole com
  delay; contador com modelo `{total}` e limite; permissões em matriz.
- **Moderação:** bloqueador de convites, canais armadilha, punições e
  avisos com motivo predefinido, registro de punições/eventos; antispam,
  links suspeitos e palavras bloqueadas. Toda punição gera registro.
- **Experiência:** XP de mensagens e de call unificados; recompensas por
  nível com limite; bônus/multiplicadores; bloqueios; mensagem de nível
  com prévia; reset só com confirmação forte.
- **Alertas sociais:** YouTube/Twitch/Bluesky com conta, destino,
  mensagem com variáveis, prévia, ativar/desativar e limite de plano.
- **Eventos/Loja:** reações, menções e drops de Estrelas por
  canal/frequência; Loja de Bugigangas em **Sonhos**, saldo visível,
  saldo insuficiente bloqueia, item comprado marcado.
- **Conta:** Seus Servidores, Premium Pessoal, Sophia de Bolso, Sonhos,
  Personalização (layout/background/insígnias), Miscelânea (coleções,
  mascotes, ship, reputações, chaves de API, diretrizes) — funcionais no
  demo; sem endpoint, vazio honesto/somente leitura.
- **Suporte/Conteúdo/Voz:** UI completa pronta para API (tickets,
  mensagem programada com prévia, canais/estatísticas de voz); núcleo
  vendável de janeiro depende dos endpoints.

## 10. Premium para Servidores

### 10.1 Valores vigentes (decisão registrada em 2026-12-16)

| Plano | Mensal | Anual (−20%) |
| --- | --- | --- |
| Grátis | R$ 0 | — |
| **Básico** | **R$ 34,99/mês** | R$ 27,99/mês · R$ 335,90/ano |
| **Completo RECOMENDADO** | **R$ 59,99/mês** | R$ 47,99/mês · R$ 575,90/ano |

Tabela oficial definida pelo Sr. Cléo em 2026-12-16, substituindo o
valor anterior (R$ 29,90/mês ou 12× R$ 25,90); página principal
consistente. Anual é sempre **calculado**
do mensal (testado), nunca digitado à mão. Catálogo do back-end precisa
acompanhar os valores novos antes do checkout real.

### 10.2 Tela e regras

- “Nós aceitamos”: **Pix, cartão de crédito, cartão de débito e boleto**.
- Alternância **Mensal/Anual −20%**; Completo com selo RECOMENDADO e
  botão Comprar verde; compra atual é **demonstração sem cobrança**;
  checkout real “em breve” até endpoint/provedor.
- Tabela **Recurso × Grátis/Básico/Completo**: canais
  YouTube/Twitch/Bluesky, acompanhamentos Premium da Twitch, contadores
  de membros, badge exclusiva no perfil, cargos de Level Up, comandos
  personalizados, multiplicador da recompensa diária, informações do
  servidor nos drops, dias sem taxas (sextas/sábados).
- Premium do servidor: ativar **Premium Key** com validade, insígnia
  personalizada com prévia, multiplicador do daily, drops e dias sem
  taxas conforme plano. Só o **dono** gerencia Premium/cobrança.
- Limite atingido nunca trava leitura: bloqueia criação, mostra
  uso/limite e oferece caminho Premium sem pressão enganosa.

## 11. Acessibilidade

- Meta: **WCAG 2.2 AA** nas telas do portal.
- Teclado completo: skip link, ordem lógica, foco visível, modais com
  prisão de foco/Esc/retorno, menus operáveis sem mouse.
- Semântica/ARIA: botões reais, `aria-current` no item ativo,
  `aria-pressed` em favorito/tema, rótulos de campos, `scope="col"`,
  nomes acessíveis traduzidos, imagens decorativas ocultas de leitores.
- Contraste reforçado nos temas claro/escuro; cor nunca é o único sinal
  (ícone + texto em estados, selos e permissões).
- `prefers-reduced-motion` respeitado; alvos de toque confortáveis;
  zoom até 200% sem perda de função nem overflow horizontal.

## 12. Internacionalização (i18n)

- Idiomas: **PT-BR (fonte), EN e ES** em página principal, login,
  servidores, painel, conta, Premium e estados/erros.
- Chave = texto PT-BR com interpolação `{nome}` e fallback PT-BR
  (`frontend/src/i18n.ts`); trocar idioma re-renderiza a tela atual sem
  perder sessão nem contexto do servidor.
- Datas, números e moeda formatados por locale; preços em R$ com
  separadores do idioma. Textos novos só entram com EN/ES ou fallback
  registrado como pendência explícita.

## 13. Responsivo e tema

- **Desktop:** menu lateral fixo + área direita; cards de servidor em 2
  colunas; tabelas completas.
- **Celular:** uma coluna, menu em grade/rolagem contida, cards em 1
  coluna, tabelas com rolagem horizontal interna, **sem overflow** da
  página e sem corte de título/botões.
- **Tema claro/escuro:** alternância na barra superior e no rodapé do
  menu; preferência da sessão/conta quando houver back-end, sem storage
  local de sessão; tema escuro consistente em todas as telas, inclusive
  modais e estados vazios.
- Rodapé do menu: identidade legível à esquerda e **Tema** à direita,
  sem sobrepor nome/perfil em nenhuma largura.

## 14. Microcopy e tom de voz

- Jovem, geek, acolhedor e direto; frases curtas, verbo no imperativo
  gentil (“Escolha um servidor”, “Configurar”, “Voltar ao Painel de
  Usuário”).
- Erros dizem **o que houve + o que fazer**: “Sua sessão expirou. Entre
  com o Discord para continuar.” Nunca código cru como mensagem principal.
- Segurança sem alarmismo: autorização explica permissões e que não lê
  mensagens; Sair/revogar explicam a consequência antes de confirmar.
- Comercial honesto: demo sem cobrança é dito na tela; limite de plano
  mostra números; nenhum “grátis” com cobrança escondida.
- Sr. Cléo é tratado com a deferência do time nas comunicações; na
  interface, o usuário é tratado pelo nome do perfil logado.

## 15. Métricas de UX e sucesso

Medir sem expor dados pessoais; eventos agregados por `guild_id`
anonimizado quando aplicável:

| Métrica | Meta inicial | Como ler |
| --- | --- | --- |
| Conversão visitante → login | Crescente semana a semana | Cliques Entrar/Painel ÷ sessões da principal |
| Login → escolha de servidor | ≥ 90% concluem | Autorizações ÷ sessões criadas |
| Servidor → primeira configuração | ≥ 70% em 7 dias | Primeiro salvar por servidor |
| Tempo até primeira configuração | Mediana < 5 min | Login até primeiro salvar |
| Erros 401/403 inesperados | Tendência a zero | Por tela/módulo, sem dado pessoal |
| Uso de Premium | Trial/chave → pago | Conversão por plano e origem |
| Satisfação do admin | Pesquisa curta pós-configuração | Nota + comentário opcional |
| Acessibilidade | Zero bloqueios críticos | Auditoria teclado/contraste por entrega |

Métrica nunca vira dado fictício na interface: painel interno e produto
são coisas diferentes.

## 16. Critérios de aceite (Definition of Done de UX)

Uma tela/jornada só está pronta quando:

1. Jornada completa testável ponta a ponta, incluindo Sair e retorno.
2. Objetivo, fluxo, estados (carregando/vazio/erro/demo/real/limite),
   RBAC leitura/escrita e limite de plano declarados nesta spec ou na
   doc de jornadas.
3. Identidade do perfil logado consistente; demo sinalizado; nenhum dado
   fictício como real; nenhum endpoint inventado.
4. Escrita com gestão no `guild_id` + CSRF; 401/403 somente leitura com
   motivo; confirmações destrutivas proporcionais.
5. Acessibilidade (§11), i18n PT-BR/EN/ES (§12), responsivo e tema
   escuro (§13) verificados em desktop e celular.
6. Lógica pura testada (filtros por perfil, limites, preços, favoritos,
   identidade da sessão) e CI verde.
7. Documentação atualizada na mesma entrega (esta spec, jornadas,
   implementação, patch notes/CHANGELOG quando for mudança de produto).
8. Valores comerciais alterados só com registro antes/depois e página
   principal consistente.

## 17. Pendências e dependências de back-end/infra

- Endpoints de Moderação, Suporte, Conteúdo e Voz (núcleo vendável) e
  das seções novas: parceiros, baú, prefixo/canais/personalizados,
  contador, experiência, alertas, eventos, loja, chave Premium e
  checkout real.
- Catálogo de planos do back-end com **34,99/59,99 e anual −20%**.
- Artes finais da mascote/identidade e substituição de emojis de
  referência.
- Ambiente em nuvem/domínio (`dash.sophia.com.br` desejado): IAM,
  região/instância, DNS, segredos e validação de salvar atrás do proxy
  same-origin antes do go-live.
- Lista oficial das 35 funcionalidades do MVP ainda a anexar/validar;
  referências externas sem confirmação (ex.: “Nix”) fora do escopo até
  confirmação.
- Conflito atual do PR nº 31 com a `develop` em
  CHANGELOG/patch-notes: resolver no merge sem perder as entradas dos
  PRs nº 31 e nº 36; CI do head precisa ser confirmado após a resolução.

## 18. Governança desta especificação

- Dona de UX: Rebeca Gomes (design/front-end/UX/ilustração), apoiando o
  Dohko como Tech Leader; decisões do Sr. Cléo prevalecem no produto.
- Mudança de jornada, valor, perfil ou estado exige atualizar esta spec,
  `ux-jornadas-sophia.md` e os cards/épicos correspondentes.
- Épicos/estórias (Michel) devem citar a seção desta spec que
  implementam; critério de aceite da estória herda o §16.
- Revisão a cada entrega relevante e antes do go-live de janeiro/2027.

> Mapa das 35 funcionalidades e leva de telas novas: [`mapa-35-funcionalidades.md`](mapa-35-funcionalidades.md).

## Adendo — Mensagens de Entrada/Saída e Editor de Mensagem (2026-12-16)

- Tela no módulo `engajamento` (subfunção `boas-vindas`): entrada
  (toggle, canal, deletar após N segundos com 0 = nunca), saída
  (toggle e canal) e DM ao entrar, cada uma com prévia no estilo do
  Discord e botão Editar.
- Editor modal: templates com confirmação, importar embed/mensagem em
  JSON, visual/JSON, vertical/horizontal, formatar JSON, testar sem
  postar, Modo Básico/Components V2, inserir canais/cargos/emojis,
  embeds completos (cor/autor/título/descrição/fields/imagem/
  thumbnail/rodapé), linhas de botões 5×5, tabela de placeholders e
  prévia ao vivo resolvendo `{@user}`/`{user.*}`/`{guild.*}`.
- Critérios: validação com mensagens claras (limites do Discord),
  RBAC por `guild_id` (gestão + CSRF; 401/403 somente leitura), demo
  em memória sinalizado, real honesto (só campos do contrato persistem;
  restante aguardando endpoint), i18n PT-BR/EN/ES, acessibilidade
  (diálogo modal, foco, Esc, rótulos) e responsivo.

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

## Adendo — Comandos utilizáveis e cargos por reação (2026-12-16)

- Comandos: liga/desliga geral real (`commands_enabled`, CSRF/RBAC por
  `guild_id`), simulador de teste por slash/sinônimo/prefixo com
  resposta honesta (bot atual × catalogado aguardando implementação) e
  toggle por comando só no demo até existir endpoint.
- Cargos por reação: CRUD de painel com pares emoji → cargo dinâmicos,
  validação, prévia e simulação `unique`; real cria/edita/publica pela
  API existente, excluir aguarda `DELETE` no back-end.

### Atualização PR nº 39 (2026-12-16)

Toggle por comando usa `GET|PUT /api/guilds/<guild_id>/commands`
(catálogo real e `enabled` do servidor, sem verdade local); embed
entregue; `mention_channel_id` anti-spam editável em Canais de
Comandos; exclusão de painel de cargos por reação ligada ao DELETE.

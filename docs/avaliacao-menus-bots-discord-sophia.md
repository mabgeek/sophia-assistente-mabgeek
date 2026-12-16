# Avaliação de menus de bots Discord — Sophia Bot (MAB GEEK)

> Pedido do Sr. Cléo: avaliar menus dos bots **Nix, Loritta, Dyno, Nekotina, ProBot e Sapphire**, com pesquisa de documentação e vídeos, relacionar às **35 funcionalidades do MVP da Sophia**, às histórias técnicas e ao recorte de infraestrutura, para fechar a lista com o Michel.
> Status: avaliação inicial a partir de fontes oficiais/públicas. **A lista das 35 funcionalidades não foi inventada neste documento — está marcada como “a confirmar” e precisa ser anexada/validada por Sr. Cléo/Michel.**
> Recorte deste documento: menu/UX de comandos e dashboard, permissões e impacto de infraestrutura. Não é decisão final de produto.

---

## 1. Resumo executivo

Os bots maduros convergem para o mesmo desenho:

1. **Slash commands como entrada principal** no Discord, agrupados por categoria/jornada, com `/help` por categoria e ajuda por comando.
2. **Dashboard web como centro de configuração**: módulos liga/desliga, permissões por cargo/canal, templates de mensagem/embed, logs e diagnóstico.
3. **Permissões em camadas**: quem pode usar o comando, quem pode configurar no dashboard (manager roles) e o que o bot pode fazer no servidor (permissões + hierarquia de cargos).
4. **Customização controlada**: comandos personalizados, templates e variáveis — poderosos, mas são a maior fonte de abuso, custo e suporte se entrarem sem limites.
5. **Diagnóstico visível**: Dyno tem `/diagnose`; Nekotina mostra “Needs your attention” no dashboard. Isso reduz suporte e deve entrar na Sophia desde o MVP.

**Recomendação para a Sophia:** menu enxuto por jornada, slash-first, dashboard por módulos com estado de saúde, permissões mínimas (nunca pedir Administrator por padrão), templates de embed versionados e observabilidade por comando. Evitar copiar a largura de Loritta/Nekotina (economia, diversão, centenas de comandos) antes de fechar as 35 funcionalidades.

### Alerta sobre “Nix” — a confirmar

A pesquisa pública encontrou ambiguidade:

- **NIX (docs.nixdc.site)**: aplicativo Windows que automatiza uma **conta de usuário** Discord (“selfbot”), com 210+ comandos por prefixo. A própria documentação avisa que isso viola os termos do Discord e pode gerar suspensão. **Não é referência segura para a Sophia**; no máximo, referência de catálogo de comandos — nunca de arquitetura.
- Há também bots chamados **Nixie/Nyx** em listagens públicas, com dashboard e módulos. 

**Pergunta obrigatória para Sr. Cléo/Michel:** qual é exatamente o “Nix” avaliado (link do bot/servidor/vídeo)? Sem isso, qualquer comparativo dele fica marcado como **a confirmar**.

---

## 2. Comparativo

| Bot | Menu/comandos | Dashboard | Permissões | Ponto forte para copiar | Evitar / risco |
|---|---|---|---|---|---|
| **Nix** *(a confirmar)* | Se for o NIX selfbot: 210+ comandos por prefixo `.`, app local no PC. Se for Nixie/Nyx: categorias e dashboard. | App local (selfbot) ou dashboard web (Nixie/Nyx). | Selfbot usa token da conta do usuário. | Catálogo amplo por categoria *(só como inventário)*. | **Selfbot viola termos do Discord; token de usuário; risco de ban.** Não usar como modelo. |
| **Loritta** | Centenas de comandos por categorias: moderação, utilidade, diversão, economia/social, imagens, música; slash + prefixo clássico; pt-BR nativo. | Painel web em português, módulos liga/desliga, comandos personalizados texto/imagem/embed, automod, boas-vindas com templates. | Configuração por servidor; comandos podem ser ativados/desativados; prefixo e idioma por servidor. | Localização pt-BR de verdade; templates de boas-vindas; personalização por servidor; identidade forte. | Escopo enorme vira dívida: economia/música/imagens custam infra, moderação de conteúdo e suporte. Não copiar largura no MVP. |
| **Dyno** | Slash commands (prefixo só para custom commands); `/help` por comando; `/diagnose`; categorias moderação/automod/logs/cargos/anúncios/lembretes. | Dashboard maduro: Commands (liga/desliga, cargos/canais permitidos), Modules, logs; sync de permissões de slash com o Discord. | Recomenda Administrator, mas documenta lista mínima; Manager/Moderator roles; overrides por comando/cargo/canal. | **Diagnóstico**, overrides por comando, sync de visibilidade de slash, docs por módulo/comando, vídeos da comunidade. | Recomendar Administrator como padrão; custom commands com variáveis avançadas sem governança. |
| **Nekotina** | Slash + prefixo `!`; `/help` abre menu por categoria; ajuda por comando com exemplos e permissões; lista web buscável e atualizada. | Dashboard muito organizado: grupos coloridos (Main, Announcements, Automation, Entertainment, Moderation, Utilities), busca Ctrl+K, barra de alterações não salvas, “Needs your attention”. | Manage Server ou Dashboard Manager Roles; desativar por canal; idioma/prefixo/fuso por servidor. | **Organização do dashboard**, busca, estado de saúde acionável, Functions (comandos/botões personalizados) com editor, templates e “Try it”. | Functions/memória viram mini-plataforma: exige sandbox, limites, auditoria e custo. Economia global e alertas sociais ampliam escopo. |
| **ProBot** | Slash-first; comandos gerais, moderação, níveis/social, embeds, tickets; esconde comandos de moderação atrás de Administrator por padrão. | Dashboard por módulos com interruptor mestre; comandos com liga/desliga, aliases, cargos/canais permitidos/bloqueados, apagar comando/resposta. | Administrator recomendado; Manager Roles acessam dashboard e ignoram restrições; Mod Roles para comandos. | Esconder comando sensível de quem não pode usar; controle fino por comando; módulos claros. | Administrator como atalho; manager que ignora tudo precisa de auditoria forte. |
| **Sapphire** | Foco em moderação/automod/logs; comandos de cargos, lock, casos/motivos predefinidos; custom commands viram slash. | Dashboard minimalista por abas: Overview, General, Permissions, Messages/Templates, Auto-Moderation, Moderation, Join/Reaction Roles, Logging, notificações sociais. Editor de mensagens/embeds. | Manager roles para configurar; cargos imunes; hierarquia do cargo do bot acima dos gerenciados. | **Templates editáveis de toda mensagem**, motivos predefinidos com alias, logs amplos, limites visíveis por recurso, changelog público e log de alterações do dashboard. | Automod com IA e notificações sociais têm custo/limites; sem módulo de níveis — não é referência para engajamento. |

Fontes na seção 10. Onde a fonte é secundária (Loritta/Sapphire), tratar números de comandos/servidores como indicativos, não como fato de planejamento.

---

## 3. Padrões de UX que se repetem

### 3.1 Descoberta
- `/help` por categoria + ajuda individual com uso, exemplos, aliases e permissões necessárias (Nekotina/Dyno).
- Lista web de comandos buscável e sempre atualizada (Nekotina).
- Comando sensível invisível para quem não pode usar (ProBot) ou sincronizado com overrides (Dyno).

### 3.2 Configuração
- Módulo com interruptor mestre + configurações próprias; comando com liga/desliga individual.
- Busca no dashboard (Ctrl+K) e agrupamento por jornada, não por nome técnico.
- Alterações não salvas visíveis, salvar aplica na hora, testar antes de publicar (“Try it” da Nekotina; editor de templates do Sapphire).
- Estado de saúde na home: permissão faltando, canal apagado, cargo acima do bot — com botão de corrigir.

### 3.3 Personalização
- Templates de mensagem/embed com variáveis (`{user}`, `{server}`), preview e limites claros.
- Comandos personalizados por servidor, com gatilho por prefixo ou botão.
- Idioma, prefixo e fuso horário por servidor.

### 3.4 Confiança
- Logs de ação/moderação e de alterações do dashboard (quem mudou o quê).
- Motivos predefinidos para punições, casos e apelação.
- Changelog público e documentação por módulo.

---

## 4. O que aproveitar e o que evitar na Sophia

### Aproveitar no MVP
1. **Menu por jornada** com `/ajuda` por categoria e ficha por comando.
2. **Dashboard por módulos** com busca, interruptor, estado de saúde e “precisa de atenção”.
3. **Permissões em 3 camadas**: usar comando ≠ configurar dashboard ≠ poder do bot.
4. **Templates de embed** com preview, variáveis permitidas e versionamento.
5. **Diagnóstico**: comando/página que diz por que algo não funciona (permissão, canal, cargo, módulo desligado).
6. **Logs** de moderação, configuração e erros, com retenção definida.
7. **pt-BR nativo** nos textos, erros e ajuda.

### Evitar / adiar
1. **Administrator por padrão** no convite. Pedir o mínimo por módulo e explicar cada permissão.
2. **Prefixo como entrada principal** e leitura de conteúdo de mensagem sem necessidade: aumenta intent privilegiada, revisão e risco.
3. **Comandos personalizados livres** sem sandbox, limites de execução, auditoria e anti-abuso.
4. **Economia, música, imagens geradas e alertas sociais** antes de validar as 35 funcionalidades: custo de mídia, direitos autorais, filas e suporte.
5. **Menu com centenas de comandos**: descoberta piora e cada comando vira superfície de permissão, teste e observabilidade.
6. **Qualquer padrão de selfbot** ou uso de token de usuário.

---

## 5. Proposta de menu da Sophia por jornada

> Estrutura proposta para mapear as 35 funcionalidades quando a lista for confirmada. Nomes de comando são sugestão, a validar com Michel.

| Jornada | Menu no Discord (slash) | Dashboard | Quem usa |
|---|---|---|---|
| **Começar** | `/ajuda`, `/sophia status`, `/sophia diagnostico` | Home com saúde, checklist de instalação, permissões faltantes | Todos / admin |
| **Comunidade** | `/perfil`, `/servidor info`, comandos sociais do MVP *(a confirmar)* | Módulos de engajamento, templates | Membros |
| **Moderação** | `/mod advertir|timeout|expulsar|banir|limpar`, `/mod caso` | Automod, motivos predefinidos, cargos imunes, logs | Moderação |
| **Cargos e entrada** | `/cargo ...` *(se estiver nas 35)* | Boas-vindas, autorole, reaction/button roles, templates | Admin/mod |
| **Conteúdo e embeds** | `/embed criar|publicar`, `/anuncio` | Editor de embed com preview, biblioteca de templates, agendamento *(a confirmar)* | Admin/mod |
| **Automação** | Comandos personalizados *(se estiver nas 35)* | Editor com teste, limites, auditoria | Admin |
| **Suporte** | `/ticket abrir|fechar` *(se estiver nas 35)* | Filas, transcrição, SLA simples | Membros/staff |
| **Configuração** | `/config idioma|canal-log|prefixo` *(mínimo)* | Settings, manager roles, permissões por comando/canal | Admin/manager |
| **Operação** | `/sophia versao`, `/sophia ping` | Logs, erros, uso por comando, limites | Staff/infra |

Regras do menu:
- No máximo **um comando raiz por jornada** com subcomandos, para caber no limite de comandos e facilitar descoberta.
- Toda ação destrutiva pede confirmação e registra motivo/caso.
- Resposta efêmera para erro de permissão/configuração; pública só quando a comunidade precisa ver.
- Botões/selects/modais para fluxo guiado; texto livre só onde for inevitável.

### Mapeamento das 35 funcionalidades — a confirmar

Para fechar com Michel, preencher uma linha por funcionalidade:

| # | Funcionalidade (lista oficial) | Jornada | Superfície (slash/dashboard/botão) | Permissão de quem usa | Permissão do bot | Dados guardados | Custo/risco infra | MVP ou depois |
|---|---|---|---|---|---|---|---|---|
| 1–35 | **A confirmar — anexar lista do Sr. Cléo/Michel** |  |  |  |  |  |  |  |

Critério de corte sugerido: entra no MVP se tiver jornada clara, permissão mínima, dado necessário identificado, critério de aceite testável e custo operacional conhecido.

---

## 6. Impacto de infraestrutura

### 6.1 Permissões e intents
- Convite com escopos `bot` + `applications.commands` e **permissões mínimas por módulo**; documentar por que cada permissão existe.
- Hierarquia: cargo da Sophia acima dos cargos que ela gerencia, abaixo de cargos administrativos sensíveis.
- Intents privilegiadas só com justificativa: membros do servidor para boas-vindas/autorole; conteúdo de mensagem apenas se automod/comandos por prefixo forem requisito confirmado. Presença, em geral, evitar.
- Dashboard com SSO Discord, manager roles, sessão segura, CSRF, auditoria de alterações e revogação.

### 6.2 Slash commands e interações
- Registrar comandos de forma versionada e idempotente no deploy; ambiente de teste com comandos de guild, produção com globais.
- Responder interação em até 3 segundos: validar rápido, deferir trabalho pesado e editar a resposta depois.
- Idempotência em botões/modais, `custom_id` versionado e expiração de fluxo.
- Autocomplete com cache e limite; nunca consultar banco sem índice a cada tecla.

### 6.3 Embeds e mídia
- Template com variáveis permitidas, escape de menções, limite de tamanho e preview igual ao Discord.
- Imagem gerada é fila + armazenamento + CDN/cache; sem isso, vira gargalo e custo. Definir retenção e tamanho máximo.
- Webhooks para anúncio/logs exigem proteção de URL e rotação.

### 6.4 Rate limit e filas
- Respeitar limites globais e por rota do Discord, com backoff, jitter e fila por servidor/canal.
- Bulk actions (limpar mensagens, autorole em massa, anúncios) sempre assíncronas, com progresso e cancelamento.
- Cooldown por usuário/comando/servidor e circuit breaker para APIs externas.

### 6.5 Escala e sharding
- MVP em EC2 único é suficiente enquanto houver um ou poucos servidores; desenhar sem estado local: configuração e dados fora do processo.
- Sharding só quando o número de servidores exigir; antes disso, separar bot, API/dashboard e workers para escalar o que dói.
- Cache de configuração por servidor com invalidação ao salvar no dashboard.

### 6.6 Observabilidade e operação
- Métricas por comando: volume, latência, erro, rate limit, permissão negada.
- Logs estruturados com `guild_id`, `command`, `interaction_id`, sem conteúdo sensível nem token.
- Alertas: bot offline, gateway desconectando, fila crescendo, erro de permissão em massa, custo.
- Página de status/diagnóstico para staff e runbook de incidentes.
- Backup de configuração/templates e teste de restauração; segredos fora do Git/Slack.

### 6.7 Segurança e abuso
- Comandos personalizados e templates são código do usuário: sandbox, lista de variáveis/ações, limites de execução e auditoria.
- Anti-spam, anti-raid e honeypot só com ação proporcional e registro de caso/apelação.
- Dados pessoais: minimizar coleta, retenção por tipo de log, exportação/exclusão quando aplicável.

---

## 7. Histórias técnicas sugeridas

> Formato: jornada + história + critério de aceite resumido. Priorizar após mapear as 35.

1. **Começar — Diagnóstico de instalação**: como admin, vejo permissões/canais/cargos faltantes e como corrigir. Aceite: home do dashboard e `/sophia diagnostico` apontam o mesmo problema com ação sugerida.
2. **Configuração — Permissões por comando**: como admin, limito comando por cargo/canal e escondo de quem não pode usar. Aceite: override reflete no Discord e tentativa negada é registrada sem vazar detalhe.
3. **Configuração — Manager roles**: como dono, delego dashboard sem dar Administrator. Aceite: manager configura módulos permitidos e toda alteração entra em auditoria.
4. **Conteúdo — Editor de embeds**: como staff, crio template com variáveis e preview. Aceite: preview fiel, variáveis validadas, versão anterior recuperável.
5. **Moderação — Caso com motivo predefinido**: como moderador, aplico ação com motivo padronizado. Aceite: caso, log, notificação e apelação referenciam o mesmo ID.
6. **Operação — Registro versionado de comandos**: como infra, publico comandos no deploy sem duplicar. Aceite: diff de comandos revisável e rollback conhecido.
7. **Operação — Fila e rate limit**: como infra, ações em massa não derrubam o bot. Aceite: fila por servidor, backoff em 429 e métrica de espera.
8. **Operação — Observabilidade por comando**: como infra, vejo erro/latência por comando e servidor. Aceite: dashboard interno com alerta de erro anormal.
9. **Automação — Comando personalizado seguro** *(se entrar nas 35)*: como admin, crio resposta personalizada com limites. Aceite: sandbox, quota, auditoria e desativação imediata.
10. **Segurança — Permissões mínimas do convite**: como dono, convido a Sophia sem Administrator. Aceite: cada módulo declara permissões e funciona ou degrada com diagnóstico claro.

---

## 8. Perguntas para fechar com Michel e Sr. Cléo

1. Qual é o **link exato do Nix** avaliado? É selfbot, Nixie ou outro?
2. Podem anexar a **lista oficial das 35 funcionalidades** com prioridade?
3. O MVP é para **um servidor MAB GEEK** ou para vários servidores desde o início?
4. Quais jornadas são obrigatórias no MVP: moderação, cargos/entrada, embeds, tickets, automação, engajamento?
5. Comandos personalizados entram no MVP ou ficam para depois?
6. A Sophia precisa ler conteúdo de mensagens (automod/prefixo) ou será slash-first?
7. Quem pode configurar o dashboard além do dono? Haverá manager roles?
8. Quais permissões do bot são aceitáveis no convite? Administrator está fora, correto?
9. Embeds serão só templates ou também imagem gerada? Qual retenção/custo aceitável?
10. Logs de moderação/configuração: retenção de quanto tempo e quem pode ver?
11. Há vídeos específicos que o Sr. Cléo quer como referência de menu? Enviar links para avaliação tela a tela.
12. Critério de sucesso do MVP: tempo de instalação, comandos mais usados, redução de suporte ou outro?

---

## 9. Recomendação de fechamento

Fechar com Michel em uma sessão curta usando a tabela da seção 5: para cada uma das 35, definir jornada, superfície, permissão, dado e custo. O que não couber com permissão mínima e observabilidade vira “depois”, mesmo que exista em Loritta/Nekotina. A Sophia ganha por ser **enxuta, pt-BR, diagnosticável e segura**, não por ter mais comandos.

---

## 10. Fontes

### Oficiais / primárias
- Dyno — Docs: https://docs.dyno.gg/
- Dyno — Commands: https://docs.dyno.gg/commands
- Dyno — FAQ: https://docs.dyno.gg/faq
- Dyno — Custom Commands: https://docs.dyno.gg/modules/customcommands
- Nekotina — FAQ: https://docs.nekotina.com/en/faq/
- Nekotina — Dashboard: https://docs.nekotina.com/en/getting-started/dashboard/
- Nekotina — Funções/comandos personalizados: https://docs.nekotina.com/pt-br/modulos/comandos-personalizados/
- Nekotina — Comandos de informação: https://docs.nekotina.com/en/commands/info/
- ProBot — FAQ: https://docs.probot.io/faq
- ProBot — Commands: https://docs.probot.io/commands
- NIX — Docs (selfbot, alerta de termos): https://docs.nixdc.site/

### Secundárias / públicas
- Loritta — guia de uso e dashboard: https://thelinuxcode.com/add-and-use-loritta-bot-on-discord/
- Loritta — visão de bots úteis/pt-BR: https://psverso.com.br/listas/bots-mais-uteis-discord/
- Sapphire — review com base na documentação: https://dbotmaker.io/review/sapphire
- Sapphire — guia de configuração: https://peakbot.pro/blog/how-to-set-up-sapphire-bot-discord
- Sapphire — guia do dashboard: https://n3tc0rd.digitalpress.blog/sapphire-discord-bot/

### Vídeos
- Dyno indica guias em vídeo da comunidade a partir da documentação oficial. Links específicos de vídeos dos demais bots: **a confirmar** com Sr. Cléo/Michel para não avaliar material desatualizado ou de outro bot homônimo.

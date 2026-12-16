# Mapa das 35 funcionalidades — telas da Sophia

> **Lacuna registrada:** a lista oficial das 35 funcionalidades do MVP
> ainda precisa ser anexada/validada pelo time (ressalva do Paulo). Este
> mapa é o recorte de trabalho a partir dos módulos/seções já
> especificados em [`especificacao-ux-sophia.md`](especificacao-ux-sophia.md)
> e [`ux-jornadas-sophia.md`](ux-jornadas-sophia.md); não inventa a lista
> oficial nem endpoints. Sem back-end: demonstração sinalizada só em
> memória; com back-end e sem endpoint: estado vazio honesto/somente
> leitura (401/403), escrita só com gestão no `guild_id`.

| # | Funcionalidade | Tela | Front-end | Back-end |
| --- | --- | --- | --- | --- |
| 1 | Boas-vindas | `engajamento` | tela pronta (demo sinalizado/estado honesto) | parcial |
| 2 | Despedida | `engajamento` | tela pronta (demo sinalizado/estado honesto) | parcial |
| 3 | Autorole | `comunidade` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 4 | Cargos por reação | `comunidade` | tela pronta (demo sinalizado/estado honesto) | parcial |
| 5 | Cargos por botão | `comunidade` | tela pronta (demo sinalizado/estado honesto) | parcial |
| 6 | Contador de membros | `contador-membros` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 7 | Permissões/RBAC | `seguranca` | tela pronta (demo sinalizado/estado honesto) | pronto |
| 8 | Bloqueador de convites | `moderacao` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 9 | Antispam, links e palavras | `moderacao` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 10 | Canais armadilha | `moderacao` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 11 | Punições e avisos | `moderacao` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 12 | Motivos predefinidos | `moderacao` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 13 | Auditoria e registros | `registros` | tela pronta (demo sinalizado/estado honesto) | parcial |
| 14 | Verificação e antirraid | `verificacao` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 15 | Tickets de suporte | `suporte` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 16 | Mensagens programadas | `conteudo` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 17 | Sugestões | `sugestoes` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 18 | Enquetes | `enquetes` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 19 | Lembretes e aniversários | `lembretes` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 20 | XP por mensagens | `experiencia` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 21 | XP em call | `experiencia` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 22 | Ranking de XP | `ranking` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 23 | Recompensas por nível | `experiencia` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 24 | Alertas sociais | `alertas-sociais` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 25 | Catálogo de comandos | `comandos-sophia` | tela pronta (demo sinalizado/estado honesto) | parcial |
| 26 | Comandos por prefixo | `comandos-prefixo` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 27 | Canais de comandos | `canais-comandos` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 28 | Comandos personalizados | `comandos-personalizados` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 29 | Eventos e drops | `eventos-sophia` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 30 | Loja e economia | `loja-bugigangas` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 31 | Premium do servidor | `plano` | tela pronta (demo sinalizado/estado honesto) | parcial |
| 32 | Parceiros e Baú de Estrelas | `parceiros` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 33 | Conta, dispositivos e sessões | `conta` | tela pronta (demo sinalizado/estado honesto) | parcial |
| 34 | Voz temporária e estatísticas | `voz` | tela pronta (demo sinalizado/estado honesto) | pendente |
| 35 | Personalização de perfil | `conta` | tela pronta (demo sinalizado/estado honesto) | pendente |

## Leva de 2026-12-16 (meter marcha)

Novas telas funcionais no modo demonstração, no menu Gestão do painel do
servidor, com subfuncionalidades leitura/escrita e RBAC:

- **Sugestões** — lista, votar/desvotar, aprovar (gestão), nova sugestão.
- **Enquetes** — votar/trocar voto com percentuais, criar enquete.
- **Lembretes e Aniversários** — agendar com validação de data, excluir.
- **Verificação e Antirraid** — método/canal/cargo, limiares e ação.
- **Ranking de XP** — tabela somente leitura (XP texto + call).

Lógica pura testada em `frontend/src/panels.ts` (`MVP_FEATURES`,
`pollPercent`, `voteSuggestion`, `validReminder`); i18n PT-BR/EN/ES e
acessibilidade (aria-pressed, progress rotulado, tabelas com escopo).

## Próximas levas sugeridas

1. Endpoints do núcleo vendável: moderação, suporte, conteúdo e voz.
2. Persistência de sugestões/enquetes/lembretes/verificação por `guild_id`.
3. Ranking/XP reais e catálogo de planos do back-end nos valores vigentes
   (Básico R$ 34,99 / Completo R$ 59,99).

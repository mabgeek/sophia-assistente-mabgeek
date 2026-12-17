<!--
TEMPLATE — Especificação técnica de front-end (Sophia)
Como usar: copie para docs/ux/especificacao-tecnica-<assunto>.md,
preencha todos os campos, apague estes comentários e abra PR para develop.
Arquivamento: ver docs/arquivamento-artefatos.md (§2 classe UX/design,
§3 nomes, §4 versionamento, §5 estados, §8 retenção permanente se aprovada).
-->
# Especificação técnica de front-end — <assunto>

| Campo | Valor |
| --- | --- |
| ID | `SPEC-FE-AAAA-NNN` |
| Estado | rascunho · em-revisao · aprovado · vigente · substituido · arquivado |
| Versão | 0.1.0 (SemVer do documento; baseline aprovada vira tag `baseline/spec-fe-<assunto>-vN`) |
| Dona | Rebeca Gomes (TL Front-end/UX) |
| Aprovadores | Rebeca (front) · Dohko (contrato/back) · Michel (requisito, se houver) |
| Cartão Trello | <link> |
| Épico/estória | <link ou ID> |
| PR / commit | <link> / `<sha>` |
| Ambiente validado | dev · tst · hml · prd + URL + versão do rodapé |
| Criado em / atualizado em | AAAA-MM-DD / AAAA-MM-DD |
| Substituído por | — |
| Reter até | permanente (se aprovado) |

## 1. Objetivo e escopo
<Problema, público, o que entra e o que fica fora. Uma frase de sucesso
mensurável.>

## 2. Referências e baseline
- Protótipo/identidade aprovada: <link + tag baseline>
- Requisito/épico: <link> · Contrato de API: <link>
- Benchmark (só inspiração estrutural, tudo original): <fonte>

## 3. Jornada e telas
| # | Tela/estado | Entrada | Saída | Print de referência |
| --- | --- | --- | --- | --- |
| 1 |  |  |  | `docs/evidencias/AAAA-MM/…` |

## 4. Componentes e estados
| Componente | Variantes | Estados (hover/foco/erro/vazio/carregando) | Acessibilidade |
| --- | --- | --- | --- |
|  |  |  | foco visível, ARIA, contraste, teclado |

## 5. Contrato com o back-end
| Ação | Endpoint | Método | Auth/CSRF/RBAC | Erros (401/403/…) | Sem back-end |
| --- | --- | --- | --- | --- | --- |
|  | `/api/guilds/<guild_id>/…` |  | sessão portal + `X-CSRF-Token` | somente leitura honesto | estado vazio, sem dado fictício |

Regras fixas: tudo por `guild_id`; nada de sessão/estado em
localStorage/sessionStorage; segredo nunca no front.

## 6. i18n, tema e responsivo
- Idiomas PT-BR/EN/ES: chaves novas listadas; página inteira traduz.
- Tema claro/escuro: tokens usados; persistência só logado com sessão.
- Breakpoints e comportamento mobile (menu, empilhamento, sem overflow).

## 7. Critérios de aceite
- [ ] Visual igual à baseline aprovada (desktop e mobile, com print)
- [ ] Todos os botões/chips clicando com ação ou feedback
- [ ] Idiomas e Tema funcionando na página inteira
- [ ] Jornada completa: página → Entrar com Discord → sessão →
      Escolha um servidor → Painel (quando aplicável)
- [ ] Sem dado interno/fictício na tela do cliente; rodapé com SemVer
- [ ] Testes automatizados + regressão do defeito (se correção)

## 8. Evidências
| Data | Ambiente/versão | Evidência (print/PDF, sem PII) | Resultado |
| --- | --- | --- | --- |
|  |  | `docs/evidencias/AAAA-MM/…` | aprovado/reprovado + motivo |

## 9. Decisões e pendências
| Data | Decisão/pendência | Dono | ADR/cartão |
| --- | --- | --- | --- |
|  |  |  |  |

## 10. Histórico de versões
| Versão | Data | Autor | Mudança |
| --- | --- | --- | --- |
| 0.1.0 | AAAA-MM-DD |  | criação |

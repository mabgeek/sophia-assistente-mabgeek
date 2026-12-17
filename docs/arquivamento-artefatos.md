# Modelo de arquivamento de artefatos — Sophia

> Vigência: 2026-12-17 · Dona do modelo: Rebeca Gomes (TL Front-end/UX) ·
> Revisão: Dohko (TL Back-end), Nones (processo/Kanban), Michel (requisitos)
> e Paulo (infraestrutura). Este documento é a fonte única de verdade para
> onde cada artefato da Sophia vive, como é nomeado, versionado, aprovado,
> retido e descartado. Em conflito com hábitos antigos, vale este modelo.

## 1. Princípios

1. **Um artefato, um lar canônico.** Cópias são links, nunca arquivos
   duplicados que divergem. Slack, Trello e chat são canais de aviso —
   nunca o arquivo.
2. **Git para o que é texto e código; objeto para o que é binário pesado.**
   Documento, especificação, decisão e código-fonte vivem no repositório.
   Build, vídeo, dump e binário grande vivem fora do Git, referenciados
   por manifesto com checksum.
3. **Nada some sem registro.** Descarte é um ato registrado (quem, quando,
   por quê), nunca um delete silencioso.
4. **Segredo e dado pessoal nunca são artefato.** Token, senha, cookie,
   print com dado pessoal e dump com PII não entram em Git, release nem
   bucket de artefatos; vivem só no cofre/ambiente e são rotacionados.
5. **Referência aprovada é imutável.** Baseline visual/contrato aprovado
   não é sobrescrito: nasce uma nova versão e a antiga vira `arquivado`.
6. **Rastreabilidade ponta a ponta:** cartão Trello → épico/estória →
   PR → commit → build → ambiente → evidência de validação, ligados por
   IDs nos metadados (§6).

## 2. Taxonomia e pastas

```text
docs/
  arquivamento-artefatos.md        ← este modelo
  arquitetura/                     DAS, diagramas, decisões (ADR-AAAA-NNN-*.md)
  requisitos/                      épicos, estórias, levantamento, mapa de funcionalidades
  ux/                              especificação UX, jornadas, inventário de telas
  artefatos/                       artes aprovadas (identidade, telas) + README-índice
  evidencias/AAAA-MM/              prints/PDFs de validação e impedimento (sem PII)
  operacao/                        ambientes/URLs, GMUD, patch notes, runbooks
  manifesto-artefatos.json         índice de artefatos fora do Git (§6)
frontend/assets/                   artes que a aplicação serve em runtime
backend/  frontend/  tests/        código (fora do escopo deste modelo)
```

| Classe | Exemplos Sophia | Lar canônico |
| --- | --- | --- |
| Decisão | DAS, ADR, matriz de responsabilidade | `docs/arquitetura/` |
| Requisito | levantamento PDF (fonte .md), épicos/estórias Michel | `docs/requisitos/` |
| UX/design | especificação UX, jornadas, identidade aprovada | `docs/ux/`, `docs/artefatos/` |
| Arte de runtime | mascote, hero, ícones servidos | `frontend/assets/` |
| Evidência | print desktop/mobile, PDF de impedimento, smoke | `docs/evidencias/AAAA-MM/` |
| Operação | ambientes/URLs, GMUD, patch notes, CHANGELOG | `docs/operacao/` + raiz |
| Build/release | bundle front, pacote back, imagem | GitHub Releases + manifesto |
| Dado operacional | backup, log, dump | bucket privado AWS (Paulo), fora do Git |

Migração dos arquivos atuais (`docs/especificacao-ux-sophia.md`,
`docs/ux-jornadas-sophia.md`, `docs/mapa-35-funcionalidades.md`,
`docs/patch-notes.md`, `docs/artefatos/*`) para as pastas acima é
incremental: mover só com PR que atualize todos os links; até lá, o
README-índice de cada pasta aponta o caminho vigente.

## 3. Convenção de nomes

- Minúsculas, sem acento, hífen como separador: `especificacao-ux-sophia.md`.
- Documento datado: `AAAA-MM-DD-<assunto>.md` (evidência, ata, impedimento).
- ADR: `ADR-AAAA-NNN-<titulo>.md`, numeração nunca reutilizada.
- Arte: `<assunto>-<variante>.<ext>` (`sophia-hero.svg`,
  `sophia-hero-mobile.svg`); original e invólucro com o mesmo radical.
- Build: `sophia-assistente-alpha-build-<semver>` (padrão já vigente);
  artefato de release: `sophia-<front|back>-<semver>-<commit-curto>.<ext>`.
- Proibido: `final`, `final2`, `novo`, `copia`, data no nome de documento
  vivo (a data vai no histórico do Git).

## 4. Versionamento

- **Documento vivo:** versão é o Git (branch `develop`, PR revisado).
  Mudança de decisão exige ADR novo ou emenda datada no próprio arquivo —
  nunca reescrever o passado sem deixar rastro.
- **Baseline aprovada** (identidade visual, contrato de API, preços):
  tag anotada `baseline/<assunto>-vN` no commit aprovado; nova aprovação
  gera `vN+1`. A baseline vigente é citada no README da pasta.
- **Aplicação:** SemVer no rodapé/manifesto (`Sophia vX.Y.Z`), uma
  pipeline por aplicação (front Node+TS, back Python); release do GitHub
  por versão promovida a hml/prd, com notas e checksums.
- **Artefato externo:** imutável por versão; corrigir = publicar versão
  nova e marcar a anterior `substituido` no manifesto.

## 5. Ciclo de vida e estados

`rascunho → em-revisao → aprovado → vigente → substituido → arquivado → descartado`

- Transição para `aprovado` exige o aprovador da classe (§7) registrado
  no PR/cartão.
- `substituido` mantém o arquivo acessível e aponta o sucessor
  (`substituido_por` no manifesto/README).
- `arquivado` sai das pastas ativas para `docs/arquivo/AAAA/` (ou tier
  frio no bucket), somente leitura.
- `descartado` só após retenção cumprida (§8) e registro no manifesto.

## 6. Metadados e manifesto

Todo artefato fora do Git (e toda baseline) tem entrada em
`docs/manifesto-artefatos.json`:

```json
{
  "id": "sophia-front-0.8.17",
  "classe": "build",
  "titulo": "Front-end Sophia 0.8.17",
  "versao": "0.8.17",
  "estado": "vigente",
  "local": "github-release:mabgeek/sophia-assistente-mabgeek@v0.8.17",
  "sha256": "<checksum do arquivo>",
  "commit": "<sha completo>",
  "cartao_trello": "https://trello.com/c/…",
  "pr": 81,
  "dono": "Rebeca Gomes",
  "aprovador": "Rebeca Gomes",
  "criado_em": "2026-12-17",
  "reter_ate": "2027-12-17",
  "substituido_por": null
}
```

Documento dentro do Git dispensa manifesto: metadado mínimo no topo
(título, vigência, dono, aprovador) como neste arquivo.

## 7. Donos e aprovação

| Classe | Dono | Aprova |
| --- | --- | --- |
| UX, identidade, front-end | Rebeca | Rebeca (pipeline front) |
| Back-end, contrato, DAS | Dohko | Dohko (pipeline back) |
| Requisitos, épicos/estórias | Michel | Michel + Sr. Cléo |
| Processo, Kanban, prazos | Nones | Nones |
| Infra, ambientes, bucket, backup | Paulo | Paulo; PRD só com Michel + Sr. Cléo + GMUD |
| Preço/comercial | Sr. Cléo | Sr. Cléo |

## 8. Retenção

| Classe | Reter | Depois |
| --- | --- | --- |
| Decisão/ADR, requisito aprovado | permanente | nunca descartar |
| Baseline aprovada | permanente (tag) | arquivar, não apagar |
| Evidência de validação/impedimento | 12 meses | arquivar ano; descartar após 24 meses |
| Build de dev/tst | 30 dias ou últimas 10 versões | descartar |
| Release hml/prd | enquanto a versão puder voltar (rollback) + 12 meses | arquivar |
| Log operacional | 90 dias quente | frio 12 meses, depois descartar |
| Backup de banco | diário 7d, semanal 4sem, mensal 12meses | expirar por lifecycle do bucket |
| Print/arquivo com PII | não arquivar | apagar após uso; registrar descarte |
| Rascunho abandonado | 90 dias sem movimento | descartar com registro |

Retenção legal/contratual futura prevalece sobre esta tabela e é
registrada como ADR. Descarte em bucket é por lifecycle policy do Paulo,
nunca manual sem registro no manifesto.

## 9. Segurança e integridade

- Bucket de artefatos privado, versionamento e criptografia em repouso
  ligados; acesso por IAM mínimo por ambiente (dev/tst/hml/prd).
- Checksum SHA-256 no manifesto conferido na promoção entre ambientes.
- Nenhum segredo em artefato: varredura de segredos no CI bloqueia PR.
- Evidência com dado pessoal é mascarada antes de arquivar; sem máscara,
  não entra (vale a regra do print de impedimento com evidência limpa).
- Arte de terceiros (benchmark) nunca é arquivada como nossa: só a
  análise original, citando a fonte.

## 10. Fluxo de trabalho

1. Nasce o cartão no Trello (Kanban vigente) antes do artefato.
2. Artefato criado na pasta da classe, nome conforme §3, metadado no
   topo/manifesto.
3. PR para `develop` citando cartão e classe; aprovador da §7 revisa.
4. Merge = `vigente`. Aviso no Slack `#sophia-assistente-mabgeek` com
   link do PR/arquivo (aviso, não cópia).
5. Promoção a hml/prd gera release + entrada no manifesto com checksum.
6. Substituição/arquivamento/descartes atualizam manifesto e README-índice
   no mesmo PR.

## 11. Auditoria

- Mensal (Nones + dono da classe): manifesto × bucket × releases —
  órfão sem manifesto é removido ou registrado em 7 dias.
- Trimestral: revisar retenções vencidas e baselines vigentes.
- Toda divergência vira cartão no Trello, não conversa solta.

## 12. Especificação técnica de front-end (por sprints)

A especificação técnica de front-end segue este modelo: nasce do
template [`templates/especificacao-tecnica-frontend.md`](templates/especificacao-tecnica-frontend.md)
(classe UX/design, ID `SPEC-FE-AAAA-NNN`, retenção permanente quando
aprovada) e é organizada por sprints — 0 fundação/arquivamento,
1 identidade/página principal, 2 SSO/sessão, 3 painel do servidor,
4 módulos/comandos, 5 Premium/conta, 6 qualidade/release — cada sprint
com entregas e critério de saída evidenciado com print. A edição em
Word (`.docx`, extensão oficial) é gerada a partir desta fonte e do
template; a fonte canônica versionada continua sendo o Markdown no Git,
e o `.docx` publicado entra no manifesto com checksum (§6).

## 13. Implantação (próximos passos)

1. Este modelo mergeado na `develop` e avisado no Slack.
2. Paulo: bucket + lifecycle conforme §8/§9 e confirmação no canal.
3. Rebeca/Dohko: READMEs-índice em `docs/artefatos/` (já existe) e
   `docs/evidencias/`; manifesto inicial com a release vigente.
4. Michel: épicos/estórias passam a nascer em `docs/requisitos/`.
5. Migração de pastas (§2) em PRs pequenos, sem quebrar links.

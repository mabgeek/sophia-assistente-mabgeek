# Referência oficial das telas — conferência PR nº 47 × versão acumulativa

Data: 2026-12-16. Responsável: Dohko (TL), com Rebeca (front) e Paulo
(infra/deploy).

## Referência

A referência oficial da aplicação, indicada pela Rebeca no Slack em
2026-12-16 (16:34) e reforçada pelo Dohko, é a **versão acumulativa das
telas do painel** publicada por ela (URL de referência das telas, com
melhorias acumuladas). É essa versão, com a identidade aprovada da
Sophia, que deve rodar em tst/hml — exatamente como está na referência,
sem tela, identidade ou comportamento faltando.

## O que o PR nº 47 cobre — e o que ele não cobre sozinho

O PR nº 47 (mergeado na `develop`, `b1ede86`) é **só de identidade**:
artes aprovadas versionadas em `frontend/assets/`
(`sophia-identidade.svg`, `sophia-pagina-principal.svg`,
`sophia-painel-cargos.svg`), marca/hero sem emoji de coruja, título em
degradê rosa/roxo/ciano, hero claro, teste de identidade (38/38) e
Premium na tabela oficial (Básico R$ 34,99 / Completo R$ 59,99, decisão
do Sr. Cléo em 2026-12-16).

Ele **não** traz as telas acumulativas por si só: as telas vêm da
`develop` completa (janela principal, Painel de controle, escolha de
servidor, janela do cliente, módulos, comandos, cargos por reação,
entrada/saída, sessões/favoritos — PRs nº 31/32/33/35/36/39/40, entre
outros). Portanto, tst/hml só estão prontos publicando a **baseline
completa da `develop`** com build do front, nunca um build parcial.

## Divergências registradas (não considerar tst/hml prontos até fechar)

1. **Build parcial no gateway (Paulo, 2026-12-16):** `dist/app/app.js`
   não publicado (fallback HTML), Recursos/Comandos vazios, painel
   vazando na landing, identidade antiga. Correção: publicar
   `index.html` + `styles.css` + `dist/` + `assets/` juntos, asset
   ausente com 404 (sem fallback HTML) e smoke check pós-deploy
   (`dist/app/app.js` com status/content-type JS e cards renderizados).
2. **Validação visual contra a referência pendente:** depois de
   republicar, Rebeca confere tela a tela contra a versão acumulativa
   (identidade, página principal, painel e funcionalidades) antes de
   anunciar tst/hml como prontos. Sem essa validação, não anunciar URL.
3. **Login/bot reais:** dependem das credenciais reais e do domínio
   HTTPS definitivo; até lá, tst/hml são validação de painel/ambiente.
4. **Catálogo de planos do back-end:** ainda no valor anterior
   (R$ 29,90/mês ou 12× R$ 25,90); atualizar para a tabela oficial
   antes de cobrar (especificação técnica §13).
5. **Comandos planejados × reais:** catálogo amplo da referência é
   planejado; comandos reais hoje são `ping`/`status`/`help`/`embed`
   com toggle por `guild_id` (PR nº 39/40). Não apresentar planejado
   como funcional.

## Critério de pronto de tst/hml

- [ ] Baseline completa da `develop` publicada (front buildado + back).
- [ ] Smoke check verde (`dist/app/app.js`, assets, cards renderizados).
- [ ] Validação visual da Rebeca contra a referência acumulativa, sem
      divergência de tela/identidade/comportamento.
- [ ] URLs registradas em `docs/ambientes-urls.md` e avisadas no canal
      só depois dos itens acima.

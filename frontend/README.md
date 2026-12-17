# Front-end da Sophia

Página principal, login via SSO do Discord e painel de gestão de comunidades
da Sophia (MAB GEEK), com a identidade visual ilustrada aprovada pelo Sr. Cléo.
Implementação em **TypeScript** (`src/`), consumindo a API real do back-end
pelo contrato de [`../docs/backend-frontend.md`](../docs/backend-frontend.md).

## Jornada aprovada

Página principal com 3 botões centrais — rosa **Convidar a Sophia**
(convite, fluxo separado), verde **Saiba mais** e roxo **Painel de
controle** → SSO do Discord se deslogado → **janela de escolha dos
servidores do usuário autenticado** → janela do cliente daquele servidor.
**Entrar com Discord é só autenticação** (`identify guilds`, nunca `bot`).

## Como rodar

```bash
cd frontend
npm ci
npm run build        # tsc (tipos) + tsc -p tsconfig.app.json (app do navegador)
npm test             # build + testes do cliente da API (node --test)
npm start            # aplicação Node+TS (PORT=8080, SOPHIA_BACKEND_URL=back Python)
# abra http://localhost:8080
```

Sem back-end alcançável na mesma origem, a página entra em **modo
demonstração sinalizado** (banner na tela, dados de exemplo só em memória).
Com o back-end no ar (Caddy same-origin repassando o cookie de sessão, sem
token no proxy), o front usa `GET /api/frontend/bootstrap`, os módulos por
`guild_id` e o estado/breadcrumb persistidos no servidor; `401`/`403`
deixam o painel somente leitura. Até o go-live, o painel publicado é
somente leitura.

## Estrutura

- `index.html` — página principal (menus, hero, funcionalidades, comandos,
  planos, suporte), janela de escolha do servidor e painel logado (menu
  lateral esquerdo + funcionalidade aberta à direita, com breadcrumb).
- `styles.css` — identidade visual: rosa-choque `#FF42AA`, roxo `#8B32FF`,
  ciano `#00D9FF`, tipografia Baloo 2 + Nunito, tema claro/escuro.
- `src/app.ts` — telas e jornada (página principal, SSO, escolha do
  servidor, módulos do painel, tema e idiomas PT-BR/EN/ES).
- `src/api.ts` — cliente tipado da API real: bootstrap, estado, módulos por
  `guild_id`, config/boas-vindas, cargos por reação (criar/publicar),
  canais/cargos; CSRF nas escritas, sem token no front e sem
  `localStorage`/`sessionStorage` para sessão, estado ou formulário.
- `src/index.ts` — tipos e formatação já existentes da stack (sem alteração).
- `tsconfig.json` — config existente (tipos, CommonJS); `tsconfig.app.json`
  compila o app do navegador (ESM) para `dist/app/`, que o `index.html`
  carrega como módulo. `dist/` e `node_modules/` ficam fora do Git.
- `src/panels.ts` — lógica pura dos painéis da conta (Estrelas, perfil,
  par ideal, onboarding, favoritos) e do filtro do menu por acesso.
- `src/i18n.ts` — dicionários EN/ES (chave = texto PT-BR, interpolação
  `{nome}`, fallback PT-BR) das telas novas e da página principal.
- `tests/` — testes do cliente da API (CSRF, somente leitura,
  salvar/recarregar favoritos), dos painéis e do i18n.

Módulos com back-end (dados reais): Visão geral, Comunidade (cargos por
reação), Segurança, Engajamento (boas-vindas), Registros e Conta. Plano
mostra o catálogo aprovado sem assinatura ativa. Moderação, Suporte,
Conteúdo e Voz têm UI completa pronta para a API: no modo demonstração
funcionam com dados de exemplo sinalizados e, com back-end sem endpoint,
abrem somente leitura com o motivo do servidor — nunca métrica fictícia
como real. O mesmo vale para os painéis da conta (Estrelas da Sophia,
Personalização e Comunidade) e para o onboarding da Casa da Sophia
(convite, conectar contas, avisos, regras e boas-vindas), acessível pelo
banner na janela de escolha de servidores. O menu lateral é filtrado
pelo acesso real do bootstrap (`can_manage` e catálogo de módulos) e
favoritos de servidor sobem para o topo da escolha e são persistidos no
servidor via `favorite_guild_ids` em `PUT /api/frontend/state` (com CSRF;
a tela recarrega o estado para validar, sem persistência local paralela).
Acessibilidade: foco visível, modais com prisão de foco/Esc, rótulos ARIA,
contraste reforçado e layout sem overflow no celular; idiomas PT-BR/EN/ES
e tema claro/escuro cobrem as telas novas. A matriz comparativa de funcionalidades
(referência Loritta × Sophia) e as prioridades estão em
[`../docs/frontend-telas-sophia.md`](../docs/frontend-telas-sophia.md).

Autorização e sessão: com back-end, **Entrar com Discord** navega para
`GET /auth/discord/login` e o Discord mostra a tela oficial de
autorização (escopos do contrato: só `identify guilds` — `email`/`bot`
são recusados pelo back-end); o callback abre a sessão do portal. No
modo demonstração, uma tela simulada equivalente (Cancelar/Autorizar)
abre a sessão de exemplo. O chip do usuário no topo mostra nome e
perfil no servidor e abre a sessão (escopos, validade, permissões).
Menu × funcionalidade × subfuncionalidade segue o perfil por
`guild_id`: escrita só com gestão, módulo implementado e fora de
somente leitura. **Sair** chama `POST /auth/logout` com CSRF, limpa
sessão/perfil/permissões/CSRF em memória e exige toda a jornada de novo.

> Jornadas de UX completas (fluxos, estados, RBAC e critérios de aceite, base para épicos/estórias): [`docs/ux-jornadas-sophia.md`](../docs/ux-jornadas-sophia.md).

> Especificação de UX de todo o projeto: [`docs/especificacao-ux-sophia.md`](../docs/especificacao-ux-sophia.md) (artefatos em [`docs/artefatos/`](../docs/artefatos/README.md)).

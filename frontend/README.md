# Front-end da Sophia

Página principal, login via SSO do Discord e painel de gestão de comunidades
da Sophia (MAB GEEK), com a identidade visual ilustrada aprovada pelo Sr. Cléo.

## Como rodar

```bash
python3 -m http.server -d frontend 8080
# abra http://localhost:8080
```

## Estrutura

- `index.html` — página principal (menus, hero, funcionalidades, comandos,
  planos, suporte) e painel logado (menu lateral esquerdo + funcionalidade
  aberta à direita).
- `styles.css` — identidade visual: rosa-choque `#FF42AA`, roxo `#8B32FF`,
  ciano `#00D9FF`, tipografia Baloo 2 + Nunito.
- `app.js` — navegação, busca de comandos, login SSO, módulos do painel
  (Visão geral, Comunidade/Cargos por reação, Moderação, Segurança, Suporte,
  Conteúdo, Engajamento, Voz, Registros, Conta e Plano) e persistência local.
- `config.js` — configuração pública. Preencha `discordClientId` para ativar o
  login real via OAuth2 do Discord; sem ele, o painel abre em demonstração.

Documentação completa da proposta, aprovação e próximos passos em
[`../docs/frontend-telas-sophia.md`](../docs/frontend-telas-sophia.md).

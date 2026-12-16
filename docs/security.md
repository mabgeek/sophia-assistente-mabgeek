# Segurança da Sophia — boas práticas

Guia de segurança da **Sophia — Assistente MabGeek**: o que já está
implementado, o que o time precisa fazer na operação e o checklist antes
de considerar a Sophia pronta para produção. Vale para bot, painel,
bancos de dados, CI/CD e contas do time.

> Regra de ouro: **segredo nenhum** em código, documento, card do Trello,
> chat, print de tela ou log. Token, Client Secret, senha e URL de
> webhook vivem só em variável de ambiente ou cofre seguro — e, se
> aparecerem em algum lugar, são tratados como **expostos** e trocados.

## 1. Segredos só por ambiente

- Toda credencial é lida de variável de ambiente, nunca do código:
  `DISCORD_BOT_TOKEN`, `DISCORD_CLIENT_SECRET`, `SOPHIA_SESSION_SECRET`,
  `SOPHIA_MONGODB_URI`, `SOPHIA_DATABASE_URL`, `SONAR_TOKEN`,
  `GRAFANA_ADMIN_PASSWORD`, senhas dos bancos do Docker Compose etc.
- `.env` fica **fora do Git** (já está no `.gitignore` e no
  `.dockerignore`); o repositório guarda só `.env.example`, sem valores
  reais.
- Na VM com systemd, os segredos ficam em `/etc/sophia/sophia.env` com
  permissão `600` (só o dono lê). No Docker, ficam no `.env` da máquina,
  nunca na imagem.
- Ao digitar segredo no terminal, use leitura oculta (`read -s` no bash,
  prompt oculto da CLI `panel-admin`), para ele não aparecer na tela nem
  no histórico.
- Logs, `--check`, dashboard e API **nunca** exibem segredo: no máximo
  dizem se ele está definido (booleano) e qual backend está em uso.
- Antes de cada PR, a varredura de segredos do CI roda sobre o código;
  achou algo, o PR não mergeia até limpar **e** rotacionar o segredo.

## 2. Rotação de token e segredos expostos

Segredo que apareceu em print, chat, card, commit ou log está
comprometido, mesmo que tenha sido apagado depois — quem viu, viu.
Procedimento:

1. **Gerar um novo** na origem:
   - Token do bot: Discord Developer Portal → aplicação Sophia → Bot →
     **Redefinir token**.
   - Client Secret: Developer Portal → OAuth2 → redefinir o secret.
   - Senha de usuário da administração: CLI `panel-admin reset-password`
     ou tela de usuários (perfil `admin`).
   - Senhas dos bancos/Grafana: trocar no serviço e no ambiente juntos.
2. **Atualizar o ambiente** onde a Sophia roda (VM/Docker) com o valor
   novo e reiniciar bot e painel.
3. **Conferir** que o valor antigo não funciona mais (o Discord invalida
   o token anterior ao redefinir) e que a Sophia voltou online
   (`!ping`, painel abre, login funciona).
4. **Registrar** a rotação (data e o quê, **sem o valor**) no card de
   segurança do Trello, para o time saber que foi feito.
5. Rotação preventiva: trocar token/secret periodicamente e sempre que
   alguém sair do time ou perder acesso a um equipamento.

## 3. Contas do time: 2FA e acesso mínimo

- **Autenticação em duas etapas (2FA) ligada** em todas as contas do
  time: GitHub, Discord, Slack e Trello — de preferência com aplicativo
  autenticador, não só SMS. Códigos de recuperação guardados em cofre,
  fora do computador de trabalho.
- Cada pessoa usa **a própria conta** em tudo; nada de conta ou senha
  compartilhada (vale também para a área de administração do painel).
- Acesso mínimo por papel: quem só revisa não precisa ser admin do
  repositório; quem não opera a VM não precisa do token. Revisar os
  acessos quando alguém entra, muda de função ou sai do time.
- Convites (GitHub, Trello, Slack, Discord) são enviados para o e-mail/
  usuário confirmado da pessoa — conferir o destinatário antes de
  enviar, para não dar acesso a um homônimo.

## 4. Proteção de branches (`main` e `develop`)

A ser ativada por um administrador do repositório (pendência conhecida —
ver card de Git Flow no Trello):

- Exigir **pull request** para entrar em `main` e `develop` (sem push
  direto), com revisão/aprovação do Tech Leader.
- Exigir os **checks do CI verdes** antes do merge (testes, varredura de
  segredos e, quando ativo, SonarQube) — depois que o workflow estiver
  ativado (ver [CI/CD](ci-cd.md)).
- Bloquear *force push* e exclusão das branches protegidas.
- Manter o histórico limpo com **squash merge**, como já é o padrão do
  time.

Enquanto a proteção formal não está ativa, a regra continua valendo por
processo: ninguém mergeia sem aprovação do Tech Leader.

## 5. Painel: HTTPS e reverse proxy

- Hoje o painel roda em HTTP local (`http://localhost:8000` na VM), o que
  é aceitável **só** para teste local. Para produção:
  - Publicar atrás de um **reverse proxy com HTTPS** (certificado
    válido, renovação automática) e redirecionar HTTP → HTTPS.
  - Cadastrar no Discord Developer Portal a **redirect URI HTTPS**
    definitiva (`https://<dominio>/auth/discord/callback`) e ajustar
    `DISCORD_REDIRECT_URI`.
  - Manter o cookie de sessão `Secure` + `HttpOnly` + `SameSite=Lax`
    (já implementado; `Secure` só é desligado para localhost). A sessão é
    persistente no servidor (rolante, 7 dias); access/refresh token do
    Discord ficam criptografados no registro, com hash de `session_id`/
    CSRF — nunca em texto puro, navegador ou log. Estado/preferências
    persistem no servidor; dado não salvo é perdido ao perder a sessão,
    sem rascunho local recuperável.
  - Não expor a porta do painel (8000) nem as dos bancos/monitoramento
    direto na internet: só o proxy escuta publicamente; Prometheus,
    Grafana e bancos ficam em rede interna/`127.0.0.1`.
- Cabeçalhos de segurança (CSP etc.), limite de tamanho de requisição e
  token CSRF nas mutações já fazem parte do painel — não remover.

## 6. Bot: permissões mínimas

- O convite OAuth2 pede **só o necessário** (ver canais, enviar
  mensagens, embeds, histórico, gerenciar cargos, reações etc.) —
  **nunca** a permissão de Administrador.
- O cargo da Sophia fica **acima** apenas dos cargos que ela atribui
  (button/reaction roles), não no topo da hierarquia do servidor.
- Intents privilegiadas (conteúdo de mensagem, membros) ligadas só
  porque as funcionalidades precisam; se uma funcionalidade sair, a
  intent sai junto.
- Bot público com a opção “Requer concessão de código OAuth2”
  **desligada**, para qualquer servidor conseguir convidar — a proteção
  está nas permissões mínimas e na configuração por servidor, não em
  esconder o convite.
- A Sophia ignora mensagens de outros bots e só age nos servidores/
  canais configurados.

## 7. Administração: RBAC e senhas

- Acesso à área do time é **individual**: usuário/senha próprios de cada
  membro (ou SSO Discord para IDs em `SOPHIA_ADMIN_USER_IDS`).
- Senhas guardadas só como **hash PBKDF2-HMAC-SHA256 com salt** por
  usuário (600 mil iterações), verificação em tempo constante, mínimo de
  12 caracteres e bloqueio após tentativas falhas. Texto puro nunca é
  salvo, logado ou devolvido pela API — nem o hash é exposto.
- **RBAC**: usuário → perfil → permissões → funcionalidades
  (`dashboard.view`, `events.view`, `users.manage`). Cada rota confere a
  permissão no back-end; esconder botão na tela não é controle de
  acesso. Dar a cada pessoa o perfil mínimo para o trabalho dela
  (`viewer`/`auditor`/`operator` antes de `admin`).
- Desativar/excluir o usuário de quem sair do time no mesmo dia.
- Modelo completo em [data-model.md](data-model.md) e operação em
  [admin-area.md](admin-area.md).

## 8. Auditoria e monitoramento

- Tudo que acontece no painel é registrado (login, mudanças de
  configuração, publicação, gestão de usuários, acessos negados, erros),
  sempre com **quem** fez e **quando** — revisar o registro quando algo
  estranho acontecer e ao investigar incidente.
- Detalhes do registro são sanitizados: segredo nunca entra na auditoria.
- Monitoramento (Prometheus/Grafana/alertas, ver
  [monitoring.md](monitoring.md)) ajuda a perceber abuso ou falha cedo:
  painel fora, erros 5xx acima do normal, exportador caído.
  `/metrics` fica na rede interna ou protegido por
  `SOPHIA_METRICS_TOKEN`; Alertmanager só notifica para destinos que a
  operação configurar, com segredos fora do Git.
- Definir uma **retenção** para o registro de eventos (hoje não há
  expiração automática) e arquivar o que for necessário antes de limpar.

## 9. Bancos de dados: acesso, backup e restauração

- MongoDB e PostgreSQL **só na rede interna** do Docker Compose (sem
  porta pública), com senhas fortes próprias — trocar os valores de
  exemplo do `.env.example` antes de subir, mantendo URI e senha
  consistentes.
- Backup regular dos dois bancos (e dos arquivos JSON, enquanto forem o
  fallback), guardado **fora da VM** — backup que mora na mesma máquina
  não protege contra perda da máquina.
  - MongoDB: `mongodump` da base da Sophia.
  - PostgreSQL: `pg_dump` da base da Sophia.
  - Volumes do Docker não são backup: copiar o dump para outro lugar.
- **Testar a restauração** periodicamente (subir uma cópia e conferir
  configurações/painéis/usuários): backup nunca testado é só esperança.
- Backup contém dados do time e configurações: tratar como sensível,
  com acesso restrito e, se possível, criptografado.
- Estrutura e decisões do modelo em [database.md](database.md) e
  [data-model.md](data-model.md).

## 10. Dependências e qualidade (CI/SonarQube)

- Manter Python, `discord.py` e dependências opcionais (`.[bot,mongo,
  postgres]`) atualizados; revisar avisos de segurança e atualizar em PR
  próprio, com testes.
- Imagens do Docker (`mongo`, `postgres`, Python) com versão fixada e
  atualização planejada, não “latest” solto em produção.
- CI em todo PR/push para `develop`/`main`: testes, `tsc --noEmit`,
  varredura de segredos e artefato da baseline — **depois** que um admin
  ativar o workflow (copiar `deploy/github-actions-ci.yml` para
  `.github/workflows/ci.yml`; ver [ci-cd.md](ci-cd.md)).
- **SonarQube/SonarCloud** no CI para qualidade e pontos de segurança do
  código: token só pelo secret `SONAR_TOKEN` do GitHub; sem o secret, o
  job é pulado e o CI não quebra.
- Revisão de código pelo Tech Leader em todo PR, com atenção a: segredo
  novo, permissão nova do bot, rota nova sem checagem de autorização e
  dado pessoal sendo gravado sem necessidade.

## 11. Dados pessoais e privacidade

- Guardar só o necessário: dados de trabalho do time (nome, papel,
  contatos de trabalho, IDs das ferramentas) e configurações por
  servidor. Nada de documento, endereço pessoal ou dado sensível sem
  necessidade e decisão registrada.
- Exemplos em documentação e testes são **fictícios**; dado real de
  pessoa não entra no repositório.
- Quem sai do time: remover acessos, desativar usuário da administração
  e avaliar o que fica registrado na auditoria.

## 12. Incidente: o que fazer

1. **Conter**: rotacionar o segredo vazado / desativar o usuário /
   tirar o serviço do ar, conforme o caso.
2. **Investigar**: registro de eventos do painel, logs do bot/painel e
   histórico do GitHub (quem acessou o quê).
3. **Corrigir**: PR com a correção e, se for o caso, novo teste.
4. **Registrar**: card no Trello (impedimento em **Bloqueados** enquanto
   durar) com o que aconteceu, o que foi feito e o que muda para não
   repetir — sem colar o segredo no card.

## Checklist de segurança para produção

Antes de considerar a Sophia em produção (hospedagem definitiva):

- [ ] Token do bot e Client Secret **rotacionados** após qualquer
      exposição em print/chat, e guardados só no ambiente/cofre.
- [ ] 2FA ligado nas contas GitHub/Discord/Slack/Trello de todo o time.
- [ ] Proteção de branches `main`/`develop` ativa (PR + aprovação +
      checks verdes, sem force push).
- [ ] CI ativado no GitHub e SonarQube/SonarCloud analisando com
      `SONAR_TOKEN` cadastrado.
- [ ] Painel atrás de **HTTPS** (reverse proxy), redirect URI HTTPS no
      Developer Portal, cookie `Secure` ligado.
- [ ] Portas internas fechadas para a internet (painel, bancos,
      Prometheus/Grafana só via proxy/rede interna).
- [ ] Permissões do bot revisadas (mínimas, sem Administrador) e cargo
      da Sophia na posição certa da hierarquia.
- [ ] Usuários da administração criados individualmente, perfis mínimos
      (RBAC), senhas fortes; nenhum usuário compartilhado.
- [ ] Senhas dos bancos e do Grafana trocadas dos valores de exemplo.
- [ ] Backup automático de MongoDB/PostgreSQL fora da VM e
      **restauração testada**.
- [ ] Auditoria ligada e revisada; retenção do registro definida.
- [ ] Alertas do monitoramento com destino configurado (quem recebe e
      como).
- [ ] Dependências e imagens atualizadas, sem aviso de segurança aberto.
- [ ] Card de segurança do Trello atualizado com o estado de cada item.

## Veja também

- [Operação](operations.md) — token, rotação e troubleshooting.
- [Área de administração do time](admin-area.md) — login, RBAC, auditoria.
- [Modelo de dados](data-model.md) — RBAC e cadastros.
- [CI/CD](ci-cd.md) — workflow, SonarQube e atualização da VM.
- [Docker](docker.md) e [Monitoramento](monitoring.md).
- [DAS](architecture.md) — decisões e limites atuais da arquitetura.

# Especificação — Migração da Sophia para a AWS

Data: 2026-12-16 · Responsável: Paulo (infraestrutura) · Sem segredos neste documento.

## 1. Objetivo

Migrar a Sophia Bot da máquina do Sr. Cléo para a AWS (conta MAB GEEK/Sophia, us-east-2), com deploy auditável, custo controlado, backup/rollback e validação do painel atrás de HTTPS.

## 2. Escopo

- Conta AWS, IAM/MFA, Budgets, EC2/EIP/SG/SSM.
- Docker Compose + Caddy, painel interno, bot com entrypoint confirmado.
- GitHub Actions OIDC/SSM, esteiras blue-green (PR #37) e GMUD.
- Domínio/DNS, OAuth2 Discord, segredos no servidor/Parameter Store.
- Cutover planejado com rollback para a máquina atual.

Fora de escopo: registrar domínio sem confirmação de quem registra/paga; expor segredos; abrir SSH; usar raiz no dia a dia.

## 3. Estado atual verificado

Conta nova us-east-2, plano pago sem créditos, Budget US$ 10, MFA raiz ativo, EC2 t3.small Ubuntu executando, EIP 18.189.147.35, SG 80/443, SSM, gp3 20 GiB, custo estimado ~US$ 20,43/mês. PR #37 mergeado (deploy desligado); PR #31 em conflito com develop.

## 4. Requisitos funcionais

- RF1 Bot conectado ao Discord a partir da EC2, com healthcheck e restart automático.
- RF2 Painel acessível via HTTPS (Caddy), escrita somente com sessão Discord + RBAC por guild.
- RF3 Deploy/rollback pelo Git (OIDC/SSM), sem chave longa, com resultado do comando SSM verificado.
- RF4 Backup restaurável de volumes e certificados; restauração testada.
- RF5 Alertas de custo (Budget) e de saúde (CloudWatch) para o e-mail da conta.
- RF6 Canal de atualizações configurado (`SOPHIA_UPDATES_CHANNEL_ID`) com permissão da Sophia.

## 5. Requisitos não funcionais

- Segurança: MFA, menor privilégio, SG mínimo, IMDSv2, segredos fora do Git/Slack/cards.
- Custo: instância enxuta, alerta US$ 10, revisão mensal; custo estimado registrado antes de escalar.
- Disponibilidade: migração em paralelo, janela de corte, rollback documentado.
- Observabilidade: logs com rotação, healthcheck interno e HTTPS público.

## 6. Critérios de aceite

- [ ] IAM administrativo/OIDC criados; raiz só para emergência.
- [ ] EC2 bootstrap validado (Docker, UFW, SSM, updates).
- [ ] Compose/Caddy sobem; healthchecks verdes; painel somente leitura até validar salvar.
- [ ] Salvar/logout validados atrás do Caddy; sem 403.
- [ ] Deploy e rollback executados com sucesso via GitHub Actions.
- [ ] Backup criado e restauração testada.
- [ ] Domínio/DNS e redirect URI atualizados; HTTPS válido.
- [ ] Bot validado em produção; máquina antiga desligada só após validação.
- [ ] Documentação wiki/GMUD atualizada e cards encerrados.

## 7. Riscos

Plano pago sem créditos (custo acima do alerta), conflito PR #31, domínio pendente, workflows aguardando admin, segredos mal migrados, downtime no corte. Mitigações: Budget, CI verde pós-conflito, confirmação prévia de domínio, inventário e rollback.

## 8. Atividades (cards Trello)

Cada atividade vira card no padrão Nones (jornada, URGENTE se prioridade alta): conta/Budget/MFA, IAM/OIDC, EC2/bootstrap, rede/EIP/SG, Compose/Caddy, segredos, workflows/Environments, domínio/DNS/OAuth2, PR #31, PR #37/GMUD, backup/rollback, cutover/validação, custo, documentação/wiki.

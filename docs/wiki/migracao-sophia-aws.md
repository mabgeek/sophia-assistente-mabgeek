# Wiki — Migração da Sophia para a AWS

> Atualizado em 2026-12-16. Sem segredos, senhas, tokens ou dados de cartão neste documento.

## Decisão

O bot Sophia deixa de rodar na máquina do Sr. Cléo e passa a rodar na nuvem AWS, na conta da MAB GEEK.

## Estado verificado (2026-12-16)

- Conta AWS nova: **MAB GEEK/Sophia**, região **us-east-2 (Ohio)**.
- Plano: **pago/padrão, sem créditos** — o fluxo de cadastro indicou inelegibilidade ao plano gratuito; qualquer recurso pode gerar cobrança.
- **AWS Budgets:** alerta mensal de **US$ 10** (80% real, 100% real e 100% previsto) para o e-mail da conta. Confirmar o e-mail de verificação dos alertas.
- **MFA do usuário-raiz ativado** (dispositivo virtual Paulo-Galaxy). Não usar raiz no dia a dia.
- **EC2 criada e executando:** `t3.small` x86_64 (2 vCPU, 2 GiB), Ubuntu Server LTS, volume raiz gp3 de 20 GiB.
- **Elastic IP:** `18.189.147.35` associado à instância.
- **Security Group:** somente entrada TCP **80/443**; **sem SSH aberto**.
- **Acesso administrativo:** SSM Session Manager (role da instância com `AmazonSSMManagedInstanceCore`), IMDSv2 obrigatório, sem par de chaves.
- Custo estimado 24×7: ~**US$ 20,43/mês** (instância ~US$ 15,18 + EBS ~US$ 1,60 + IPv4/EIP ~US$ 3,65), antes de transferência, snapshots e impostos — acima do alerta de US$ 10, que deve disparar.

## Contexto do projeto

- **PR #37** (esteiras dev/teste/homologação/produção blue-green) mergeado na `develop`; deploy ainda desligado.
- **PR #31** (painel/SSO) fora de rascunho, com conflito com a `develop`, aguardando resolução/re-revisão e CI verde antes do merge.
- GMUD das esteiras publicado em `docs/gmud/`; aprovação e janela ainda são pré-requisitos.

## Arquitetura alvo

1. EC2 enxuta + Elastic IP + Security Group 80/443.
2. Docker Compose + Caddy (HTTPS), painel somente na rede interna.
3. Deploy por GitHub Actions com **OIDC + SSM**, sem chave longa; rollback versionado.
4. Segredos somente no servidor/Parameter Store — nunca em Git, Slack ou cards.
5. Backup de volumes/certificados, CloudWatch/alarmes e Budgets.
6. Domínio/DNS definidos antes do go-live (candidato: `dash.sophia.com.br`, pendente de confirmação de registro/pagamento).
7. Validar painel, salvar e logout atrás do Caddy antes de liberar escrita pública.

## Pendências / próximos passos

Ver especificação: `docs/especificacoes/especificacao-migracao-sophia-aws.md` e cards Trello da migração.

- Criar usuário/role administrativa de uso diário (não usar raiz).
- Configurar provedor OIDC do GitHub e role de deploy com menor privilégio.
- Copiar/ativar workflows (admin) e GitHub Environments.
- Bootstrap da EC2: Docker, UFW 80/443, SSM, unattended-upgrades.
- Publicar pacote `infra/` e validar Compose/Caddy/healthchecks.
- Definir domínio/DNS e redirect URI OAuth2 do Discord.
- Inventário da máquina atual, migração em paralelo, janela de corte, validação do bot e rollback.
- Resolver conflito do PR #31 e revalidar painel atrás do Caddy.
- Configurar `SOPHIA_UPDATES_CHANNEL_ID` e permissão da Sophia no canal de atualizações.
- Confirmar e-mail de verificação dos alertas do Budget e revisar custo mensal.

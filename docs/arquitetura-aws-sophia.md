# Arquitetura AWS — Sophia Bot (MAB GEEK)

> Documento de arquitetura e configuração passo a passo do ambiente AWS da Sophia Bot, pedido pelo Sr. Cléo em 15/12/2026.
> Responsável pelo acompanhamento de infraestrutura: Paulo. Equipe envolvida: Sr. Cléo, Mabel, Nones, Michel, Dohko e Paulo.
> Status: proposta inicial enxuta para subir a aplicação em EC2 e evoluir sem retrabalho. Itens marcados como **a confirmar** não devem ser assumidos como decisão.

---

## 1. Objetivo, escopo e visão geral

### 1.1 Objetivo

Tirar a Sophia Bot da VM local e colocá-la em um ambiente AWS simples, seguro, observável e com custo controlado, de forma que a equipe consiga:

- manter o bot do Discord e o painel web no ar de forma contínua;
- fazer deploy a partir do GitHub com rollback conhecido;
- proteger segredos (principalmente o token do Discord) fora do Git e do Slack;
- saber rapidamente se a aplicação caiu, se o disco encheu ou se o custo saiu do previsto;
- evoluir depois para uma arquitetura mais robusta sem reescrever a aplicação.

### 1.2 Fatos conhecidos (verificados na conversa/canal em 15/12/2026)

- O suporte da Amazon resolveu o problema de criação da conta AWS, segundo o Sr. Cléo.
- A intenção registrada foi subir a aplicação para o EC2 ainda naquele dia.
- Antes, a VM da Sophia rodava local e estava operacional.
- Stack conhecida pelo canal: Python no back-end, TypeScript no front-end, painel de controle web, SSO com Discord, gerador de embeds e bot do Discord.
- Repositório: `mabgeek/sophia-assistente-mabgeek`. Paulo tem leitura; escrita ainda não confirmada.
- Trello: o quadro da MAB GEEK ainda não estava visível para o Paulo; foi dito que permissão de escrita pode ser concedida (admin no Trello teria limitação/custo — a confirmar no plano atual).
- Sonar: ainda sem projeto/token criado, segundo retorno anterior no canal.
- URL de convite do bot: ainda pendente o ajuste de “Requer concessão de código OAuth2” no Developer Portal, segundo retorno anterior no canal.

### 1.3 Premissas desta proposta (validar antes do go-live definitivo)

- O tráfego inicial é baixo/moderado (comunidade e equipe), sem necessidade imediata de alta disponibilidade em várias zonas.
- Uma única instância EC2 bem configurada basta para a primeira fase, desde que haja backup, monitoramento e procedimento de recuperação.
- O painel web precisa ser acessível por HTTPS; o bot se conecta ao Discord por saída (outbound), sem precisar expor portas de entrada próprias além do painel.
- Não há, nesta fase, requisito confirmado de banco de dados gerenciado, filas ou processamento pesado.

### 1.4 Itens a confirmar

Domínio/subdomínio do painel, região AWS, tamanho da instância, banco de dados (se existe e qual), volume de tráfego, orçamento mensal aprovado, quem detém o acesso root/IAM, quem pode aprovar custo, janela de manutenção e responsável por plantão. A tabela completa está na seção 12.

### 1.5 Diagrama da arquitetura inicial

```mermaid
flowchart LR
    U[Usuários / equipe] -->|HTTPS 443| DNS[DNS do domínio<br/>a confirmar]
    DNS --> EIP[Elastic IP]
    EIP --> EC2

    subgraph VPC[VPC]
        subgraph PUB[Subnet pública]
            EC2[EC2 Sophia<br/>reverse proxy HTTPS<br/>painel web + API<br/>bot Discord]
            EBS[(Volume EBS<br/>criptografado)]
            EC2 --- EBS
        end
    end

    EC2 -->|outbound 443| DISCORD[Discord API / Gateway]
    EC2 -->|outbound 443| GH[GitHub]
    EC2 --> SSM[SSM Parameter Store<br/>ou Secrets Manager]
    EC2 --> CW[CloudWatch<br/>logs, métricas e alarmes]
    EBS --> SNAP[Snapshots EBS<br/>Data Lifecycle Manager]
    GH -.->|CI/CD futuro<br/>GitHub Actions + OIDC| EC2
    ADMIN[Admins com MFA] -->|Session Manager<br/>sem abrir SSH| EC2
    BUDGET[AWS Budgets<br/>alertas de custo] --> ADMIN
```

Leitura do diagrama: só o painel web recebe tráfego de entrada (80/443). Administração é feita por AWS Systems Manager Session Manager, sem porta SSH aberta. Segredos ficam fora da instância em serviço gerenciado. Backup é por snapshot do volume, com teste de restauração.

---

## 2. Arquitetura alvo inicial em EC2

### 2.1 Quando uma EC2 basta — e quando evoluir

Uma EC2 basta enquanto: o tráfego couber em uma instância pequena/média, uma janela curta de indisponibilidade em manutenção for aceitável, e o estado da aplicação couber em disco local com backup (ou em serviço externo já existente).

Sinais para evoluir, nesta ordem provável:

1. **Banco gerenciado (RDS)** quando houver dados que não podem ficar só no disco da instância ou quando backup/restauração precisarem ser mais simples e frequentes.
2. **Application Load Balancer + 2 instâncias** (ou ECS/Fargate) quando indisponibilidade de uma instância virar problema real ou o tráfego crescer.
3. **S3** para arquivos/anexos gerados, tirando arquivo do disco local.
4. **CloudFront** se o painel tiver público amplo ou muitos assets estáticos.
5. **Filas (SQS)** se surgirem tarefas demoradas que hoje travam requisições.

Não começar por essa lista. Começar simples, medir e evoluir com evidência.

### 2.2 Região, VPC e subnet

- **Região:** a confirmar. Critérios: latência para o público principal (Brasil sugere avaliar São Paulo `sa-east-1`), custo na região, disponibilidade dos serviços e onde a conta já foi criada. Registrar a decisão e não espalhar recursos em várias regiões sem motivo.
- **VPC:** usar uma VPC dedicada ao projeto (não misturar com experimentos pessoais), com CIDR privado simples, por exemplo `10.0.0.0/16` (confirmar que não conflita com rede local/VPN da equipe).
- **Subnet:** para a fase inicial, uma subnet pública para a EC2 do painel. Se no futuro houver banco, ele vai para subnets privadas, sem IP público.
- **Tags em tudo:** `Project=sophia-bot`, `Env=prod` (ou `dev`), `Owner=<responsável>`, `ManagedBy=manual` (depois `terraform`/`cdk` se adotarem IaC). Tag é o que permite enxergar custo e limpar recurso esquecido.

### 2.3 Security groups

Um security group para a instância, por exemplo `sg-sophia-app`, com o mínimo:

| Direção | Porta | Origem/destino | Motivo |
|---|---|---|---|
| Entrada | 443/TCP | `0.0.0.0/0` (e `::/0` se houver IPv6) | Painel web HTTPS público |
| Entrada | 80/TCP | `0.0.0.0/0` | Apenas redirecionar para HTTPS e/ou desafio de certificado; avaliar fechar depois |
| Entrada | 22/TCP | **não abrir** na configuração alvo | Administração via Session Manager |
| Saída | 443/TCP | `0.0.0.0/0` | Discord, GitHub, AWS APIs, atualizações |
| Saída | 53 UDP/TCP, 123 UDP | conforme necessidade | DNS e NTP, se a saída for restringida |

Regras práticas:

- Nunca abrir 22 para `0.0.0.0/0`. Se SSH for indispensável em uma emergência, abrir só para o IP público atual de quem vai acessar (`/32`), por tempo curto, e remover em seguida.
- Não expor porta da aplicação (ex.: 8000/3000) para a internet. O reverse proxy local é quem fala com a aplicação em `127.0.0.1`.
- Não expor banco de dados. Se houver banco na própria instância na fase inicial, ele escuta só em localhost.
- Revisar o security group a cada mudança de arquitetura; regra esquecida é porta aberta esquecida.

### 2.4 IP elástico, domínio e HTTPS

- Associar um **Elastic IP** à instância para o endereço público não mudar em stop/start. Atenção: Elastic IP alocado e não associado pode gerar custo; associar ou liberar.
- **Domínio:** a confirmar (ex.: subdomínio do domínio da MAB GEEK para o painel). Apontar o registro DNS (A/AAAA) para o Elastic IP. Se o DNS estiver no Route 53, facilita automação; se estiver fora, também funciona.
- **HTTPS:** certificado válido é obrigatório para o painel (SSO com Discord e cookies de sessão não devem trafegar em HTTP). Opções:
  - **Caddy** como reverse proxy com HTTPS automático (Let's Encrypt) — simples para uma instância.
  - **Nginx + Certbot** — mais conhecido, exige renovação monitorada.
  - No futuro, com ALB, certificado no AWS Certificate Manager.
- Forçar redirecionamento HTTP → HTTPS, HSTS depois de validar o HTTPS, e cookies `Secure`, `HttpOnly` e `SameSite` no painel.
- Atualizar as URLs de redirect do SSO/OAuth do Discord para o domínio final antes de anunciar o painel.

### 2.5 Tamanho da instância e disco (a confirmar com medição)

Não fixar tamanho sem medir a VM local atual (CPU, memória, disco e comportamento do bot). Como ponto de partida para teste, uma instância de uso geral/burst pequena com 2 vCPU e 2–4 GB de RAM costuma ser suficiente para bot + painel leve, mas isso é **hipótese a validar**, não decisão. Antes de contratar definitivo:

1. Medir na VM local: uso médio e pico de CPU/RAM, tamanho do projeto e dos dados, crescimento semanal.
2. Escolher o menor tamanho que atenda com folga; subir de tamanho depois é fácil.
3. Volume EBS gp3 criptografado, com tamanho inicial confortável e alarme de disco. Ativar criptografia por padrão na conta/região.
4. Avaliar arquitetura ARM (Graviton) só se todas as dependências tiverem suporte; não trocar de arquitetura no dia do go-live sem testar.

---

## 3. IAM, acesso humano e acesso à instância

### 3.1 Conta root

- A conta **root** é só para tarefas que exigem root. Não usar no dia a dia, não compartilhar senha e **não criar access keys de root**.
- Ativar **MFA** no root, senha forte e única guardada em cofre de senhas da organização, e-mail da conta sendo um e-mail controlado pela MAB GEEK (idealmente lista/alias, não e-mail pessoal de uma única pessoa).
- Registrar quem são os guardiões do root e o procedimento de emergência (“break-glass”): quem aprova, quem executa e onde fica registrado.
- Configurar contatos alternativos da conta (faturamento, operações e segurança) para alertas não dependerem de uma pessoa só.

### 3.2 Pessoas: Identity Center ou IAM com menor privilégio

Preferência, nesta ordem:

1. **AWS IAM Identity Center** para acesso humano com credenciais temporárias, se a conta/organização já estiver estruturada para isso.
2. Se for conta única e simples, usuários IAM individuais (nunca usuário compartilhado), cada um com MFA, agrupados por função.

Grupos/funções sugeridos (ajustar nomes e pessoas com Sr. Cléo/Mabel):

| Grupo/papel | Quem (sugerido) | Permissão típica |
|---|---|---|
| `sophia-admins` | Sr. Cléo, Mabel (e Paulo se aprovado) | Administração da conta do projeto, com MFA |
| `sophia-infra` | Paulo, Dohko | EC2, rede, SSM, CloudWatch, backup do projeto |
| `sophia-readonly` | Nones, Michel e demais interessados | Leitura de console, logs e custos |
| `sophia-billing` | Sr. Cléo, Mabel | Faturamento, Budgets e Cost Explorer |

Regras:

- Menor privilégio: começar com leitura e liberar o necessário por serviço/recurso do projeto, usando tags e ARNs quando possível. Evitar `AdministratorAccess` como padrão permanente para todo mundo.
- MFA obrigatório para console e para ações sensíveis.
- Access keys de longa duração só quando não houver alternativa; preferir credenciais temporárias. Nunca commitar access key no GitHub, Slack ou Trello.
- Revisar acessos periodicamente e remover quem saiu do projeto no mesmo dia.
- Ativar **CloudTrail** na conta para auditar quem fez o quê. Sem trilha, incidente vira achismo.

### 3.3 Role da instância EC2

A instância recebe uma **IAM role** própria (instance profile), por exemplo `role-sophia-ec2`, somente com o que a aplicação precisa, por exemplo:

- `AmazonSSMManagedInstanceCore` para Session Manager e inventário/patch via Systems Manager;
- leitura dos parâmetros/segredos específicos da Sophia no Parameter Store/Secrets Manager (escopo por prefixo, ex.: `/sophia/prod/*`);
- escrita de logs no CloudWatch Logs (grupo de logs do projeto);
- acesso ao bucket S3 do projeto, se/quando existir.

Nada de access key gravada na instância. Se a aplicação precisa de credencial AWS, ela usa a role via metadata da instância, com **IMDSv2 obrigatório**.

### 3.4 Acesso administrativo: Session Manager primeiro, SSH como exceção

Configuração alvo: **sem porta 22 aberta**, acesso por AWS Systems Manager Session Manager, controlado por IAM e registrado. Requisitos: SSM Agent na instância, role com a policy do Systems Manager e saída HTTPS para os endpoints do serviço (ou VPC endpoints, se a subnet um dia for privada sem internet).

Se SSH for usado em uma fase de transição:

- chave individual por pessoa (nunca chave compartilhada), com passphrase;
- security group liberando 22 só para o IP atual de quem acessa;
- login por senha desativado, root login desativado;
- usuário nominal ou usuário de deploy com sudo controlado e registrado;
- remover a regra de SSH assim que o Session Manager estiver validado.

---

## 4. Preparação da instância e execução da aplicação

### 4.1 Sistema operacional e base

- AMI Linux atual e suportada (ex.: Amazon Linux 2023 ou Ubuntu LTS — decidir pela familiaridade da equipe e registrar). Nada de imagem antiga sem suporte.
- Atualizar o sistema na criação e definir rotina de patch (Systems Manager Patch Manager ou janela manual mensal, com snapshot antes).
- Fuso horário e NTP corretos; logs com horário consistente facilitam investigação.
- Swap apenas se fizer sentido para o tamanho escolhido; não usar swap para esconder falta de memória.
- Firewall local opcional como segunda camada; a barreira principal é o security group.

### 4.2 Usuários e layout de diretórios

- Usuário de deploy/serviço dedicado, por exemplo `sophia`, sem login interativo desnecessário e dono apenas dos diretórios da aplicação.
- Layout sugerido:

```text
/opt/sophia/            # releases da aplicação (uma pasta por versão)
/opt/sophia/current ->  # link simbólico para a release ativa
/etc/sophia/            # configuração não secreta e units (permissões restritas)
/var/lib/sophia/        # dados persistentes locais, se existirem
/var/log/sophia/        # logs locais (se não forem só journald/CloudWatch)
```

- Segredo não fica em `/opt/sophia` nem no repositório. Ver seção 5.

### 4.3 Runtime Python/Node

- Fixar versões de Python e Node compatíveis com o projeto e registrar no repositório (ex.: `.python-version`, `engines` no `package.json` ou equivalente).
- Python: ambiente virtual por release ou imagem de contêiner; dependências travadas (`requirements.txt` com versões ou lockfile do gerenciador usado).
- Front-end TypeScript: build gerando artefatos estáticos servidos pelo reverse proxy ou pela própria aplicação, conforme o desenho atual do painel.
- Não instalar dependência “na mão” sem registrar: o próximo deploy precisa reproduzir o mesmo ambiente.

### 4.4 Processo gerenciado: recomendação

**Recomendação para a fase inicial: contêiner (Docker Compose) ou systemd — escolher um e padronizar.**

- **Docker Compose** é recomendado se a equipe já tiver ou aceitar criar `Dockerfile`/`compose.yaml`: isola runtime, facilita rollback por imagem/tag e aproxima o ambiente local do EC2. Cuidado para não transformar Compose em “mini-Kubernetes” com serviços demais.
- **systemd** é recomendado se a aplicação já roda bem como processo simples: units separadas para bot e painel/API, `Restart=on-failure`, usuário dedicado, limites de recurso e logs no journald.
- Em qualquer opção: bot e painel devem poder reiniciar de forma independente, subir no boot da instância e ter health check simples.

Exemplo de responsabilidade das units/serviços (nomes a ajustar):

| Serviço | Função | Porta local sugerida |
|---|---|---|
| `sophia-bot` | Bot do Discord (Gateway/REST) | sem porta pública |
| `sophia-web` | Painel/API | `127.0.0.1:8000` (exemplo) |
| `caddy` ou `nginx` | Reverse proxy HTTPS | 80/443 públicas |

### 4.5 Reverse proxy

- Termina o HTTPS, redireciona HTTP → HTTPS e faz proxy só para `127.0.0.1:<porta-da-aplicação>`.
- Headers de segurança básicos, limite de tamanho de upload compatível com o painel e timeouts coerentes com o SSO.
- Logs de acesso separados dos logs da aplicação, com rotação.
- Página/rota de health check leve (ex.: `/healthz`) que não exponha informação sensível e não dependa de serviços externos para responder “processo vivo”. Se quiser checagem profunda (Discord/banco), separar de `/readyz` interno.

---

## 5. Segredos e configuração

### 5.1 Regra principal

Token do Discord, client secret do SSO, senhas de banco, chaves de API e qualquer credencial **nunca** vão para Git, Slack, Trello, card, print ou documento. Se um segredo vazar em um desses lugares, considerar comprometido e rotacionar.

### 5.2 Onde guardar

| Tipo | Onde | Observação |
|---|---|---|
| Configuração não secreta | Arquivo de configuração versionado ou variáveis de ambiente documentadas | Ex.: nome do ambiente, URL pública, nível de log |
| Segredo da aplicação | **SSM Parameter Store (SecureString)** ou **AWS Secrets Manager** | Acesso só pela role da instância e por admins aprovados |
| Segredo de CI/CD | GitHub Actions com OIDC para AWS; segredos do GitHub só para o que não for AWS | Evitar access key de longa duração no GitHub |
| Senha root/MFA | Cofre de senhas da organização | Fora da AWS e fora do Slack |

Parameter Store costuma bastar e ser simples para poucos segredos; Secrets Manager é preferível quando rotação automática e auditoria mais rica forem necessárias. Decidir um padrão e registrar.

### 5.3 Como a aplicação consome

- Na subida, o serviço lê os parâmetros do prefixo do ambiente (ex.: `/sophia/prod/DISCORD_TOKEN`) usando a role da instância e injeta como variável de ambiente do processo.
- Arquivo `.env` local, se existir, fica fora do Git, com permissão `600`, dono do usuário do serviço, e é tratado como cópia temporária — a fonte da verdade é o Parameter Store/Secrets Manager.
- Logs nunca imprimem segredo, token, header `Authorization` ou URL com credencial.
- Rotação: trocar o valor no cofre, reiniciar o serviço, validar no Discord/painel e só então revogar o valor antigo quando aplicável.

### 5.4 Inventário mínimo de segredos/configurações a mapear

Token do bot Discord; client ID/secret do OAuth/SSO Discord; segredo de sessão/cookies do painel; credenciais de banco (se houver); chaves de serviços externos usados pelo gerador de embeds ou integrações; URL pública do painel; IDs de servidor/canais do Discord quando forem configuração, não segredo.

---

## 6. Deploy, CI/CD e qualidade

### 6.1 Fluxo inicial (manual assistido, mas repetível)

Enquanto a escrita do Paulo no GitHub e o CI/CD não estiverem prontos, o deploy deve seguir um roteiro fixo, sem improviso:

1. Confirmar branch/tag/commit que vai para produção e registrar no card/Slack.
2. Snapshot ou backup rápido se a mudança tocar dados/configuração sensível.
3. Na instância, baixar a release para uma pasta nova (ex.: `/opt/sophia/releases/<data>-<commit>`), nunca sobrescrever a release ativa no lugar.
4. Instalar dependências e gerar build do front-end nessa pasta.
5. Rodar migrações, se existirem, com backup prévio e plano de volta.
6. Apontar `/opt/sophia/current` para a nova release (ou trocar a tag da imagem no Compose).
7. Reiniciar somente os serviços afetados.
8. Validar health check, logs, login no painel, SSO e um comando/resposta do bot em ambiente controlado.
9. Registrar versão implantada, horário, responsável e resultado.

### 6.2 Rollback

- Manter pelo menos a release anterior intacta na instância.
- Rollback = reapontar `current` (ou a tag da imagem) para a versão anterior, reiniciar e validar.
- Se houve migração de dados incompatível, rollback de código pode não bastar: por isso migração precisa de backup e, quando possível, ser compatível com a versão anterior.
- Testar o rollback uma vez em janela tranquila; rollback nunca testado é só uma esperança.

### 6.3 CI/CD futuro com GitHub Actions + OIDC

Quando o acesso de escrita e as permissões estiverem resolvidos:

- GitHub Actions assume uma **IAM role via OIDC** (`token.actions.githubusercontent.com`), sem access key guardada no GitHub.
- A trust policy da role restringe por repositório e, idealmente, por branch/ambiente de produção.
- Pipeline sugerido: testes e lint → build → análise Sonar → artefato/imagem → deploy aprovado (environment protegido no GitHub) → health check → notificação.
- Deploy para EC2 pode ser via Systems Manager (Run Command/SSM document) ou publicação de artefato em S3 + comando de atualização na instância. Evitar abrir SSH só para o CI.
- Proteger a branch principal, exigir revisão e não permitir deploy direto de branch qualquer para produção.

### 6.4 Sonar

- Criar o projeto no Sonar, gerar token com escopo mínimo e guardá-lo como segredo do CI (nunca no repositório).
- Começar com análise informativa; depois transformar em quality gate que bloqueia merge/deploy quando a equipe estiver acostumada.
- Registrar responsável pelo Sonar (Dohko/Paulo, a confirmar) e onde fica o token.

---

## 7. Dados, backup e recuperação

### 7.1 Onde ficam os dados

A confirmar com Dohko/equipe: a Sophia guarda dados onde hoje? Possibilidades: arquivos locais, SQLite, banco externo, Dropbox ou outro serviço citado em fases anteriores do projeto. A arquitetura muda conforme a resposta:

- **Arquivo/SQLite local:** backup do volume + cópia lógica dos arquivos/dump; cuidado com escrita concorrente entre bot e painel.
- **Banco gerenciado futuro (RDS):** backup automático do RDS, subnet privada e credencial no cofre.
- **Arquivos/anexos:** preferir S3 com versionamento a disco local quando o volume crescer.

Enquanto não confirmar, tratar o disco da EC2 como se contivesse dados importantes.

### 7.2 Backup da instância

- **Snapshots EBS automáticos** com Amazon Data Lifecycle Manager, por tag da instância/volume.
- Retenção inicial sugerida: snapshots diários por 7 dias e semanais por 4 semanas, ajustando por custo e necessidade. Registrar a política escolhida.
- Snapshot manual antes de mudança grande (upgrade de sistema, migração, troca de tamanho).
- Criptografia do volume e dos snapshots ativada.
- Se houver banco, backup lógico adicional (dump) fora da instância, porque snapshot de disco não substitui backup consistente de banco em todos os casos.

### 7.3 Teste de restauração

Backup só conta depois de restaurar:

1. Criar volume/instância temporária a partir de um snapshot recente.
2. Subir a aplicação ou ao menos validar arquivos/dados essenciais.
3. Medir tempo de recuperação e anotar o passo a passo que funcionou.
4. Apagar os recursos temporários ao final para não gerar custo.
5. Repetir periodicamente (ex.: mensal no início) e depois de mudanças grandes.

### 7.4 Recuperação de desastre simples

Cenário alvo inicial: perder a instância e conseguir recriar outra a partir de snapshot + código no GitHub + segredos no cofre + este documento. Para isso, nenhum passo essencial pode existir só “na cabeça” de uma pessoa ou só dentro da instância perdida.

---

## 8. Observabilidade

### 8.1 Logs

- Logs da aplicação, do bot e do reverse proxy com horário, nível e contexto suficiente para investigar, sem segredos.
- Enviar para **CloudWatch Logs** (agente do CloudWatch ou integração do serviço) com retenção definida, por exemplo 30 dias no início, ajustando por custo/necessidade.
- Rotação de logs locais para o disco não encher em silêncio.
- Padronizar mensagens de erro e registrar versão/commit em cada deploy e na inicialização.

### 8.2 Métricas e alarmes básicos

CloudWatch padrão já entrega CPU, rede e status checks da instância. Memória e disco precisam do **CloudWatch Agent** ou coleta equivalente.

Alarmes mínimos, notificando e-mail/SNS de responsáveis (e Slack apenas se houver integração aprovada):

| Alarme | Sugestão inicial | Ação esperada |
|---|---|---|
| Status check da instância falhando | 2 períodos seguidos | Verificar instância e aplicação; recuperar/reiniciar conforme runbook |
| CPU alta sustentada | > 80% por 10–15 min | Investigar processo, tráfego ou tamanho da instância |
| Memória alta | > 85% por 10 min | Investigar vazamento/processo; avaliar tamanho |
| Disco alto | > 80% (aviso) e > 90% (crítico) | Limpar logs/artefatos, expandir volume se necessário |
| Health check HTTP falhando | checagem externa ou métrica customizada | Ver painel, proxy, certificado e processo |
| Erros 5xx / exceções | aumento anormal | Olhar logs da release atual; rollback se começou no deploy |
| Custo | ver seção 9 | Investigar recurso esquecido ou uso anormal |

### 8.3 Uptime e validação externa

- Checagem externa simples do painel HTTPS e da rota de health, para detectar queda mesmo se a AWS estiver “verde” por dentro.
- Registrar incidentes de forma curta: início, impacto, causa, correção e prevenção. Isso alimenta os cards de infraestrutura.

---

## 9. Custos e guardrails

> Sem preço exato neste documento: preço de EC2, EBS, IP e tráfego varia por região, tamanho e tempo de uso. Validar na calculadora oficial de preços da AWS e no Cost Explorer depois dos primeiros dias, com o orçamento aprovado pelo Sr. Cléo/Mabel.

### 9.1 Onde o custo nasce nesta arquitetura

Principalmente: instância EC2 ligada 24×7, volume EBS, snapshots retidos, tráfego de saída, Elastic IP não associado, logs/métricas em excesso e recursos de teste esquecidos. NAT Gateway, load balancer e banco gerenciado só entram quando a arquitetura evoluir — e mudam o custo de forma relevante, então exigem decisão consciente.

### 9.2 Guardrails obrigatórios desde o primeiro dia

1. **AWS Budgets** mensal do projeto com alertas em percentuais do orçamento aprovado (ex.: 50%, 80% e 100% do valor real, mais alerta de previsão). Destinatários: Sr. Cléo, Mabel e Paulo, conforme aprovação.
2. Alertas de faturamento/Free Tier quando aplicável, para não descobrir custo só no fechamento.
3. **Tags** em todos os recursos (`Project`, `Env`, `Owner`) e revisão semanal inicial no Cost Explorer agrupando por serviço e tag.
4. Rotina de limpeza: instâncias de teste paradas/removidas, volumes soltos, snapshots antigos, IPs não associados e imagens/artefatos sem uso.
5. Ambientes de teste, se existirem, com horário de desligamento ou remoção programada. Produção do bot, por natureza, tende a ficar ligada.
6. Qualquer serviço novo com custo recorrente relevante entra com estimativa, responsável e critério de desligamento registrados antes da criação.

### 9.3 Estimativa qualitativa

Para uma instância pequena ligada o mês todo, com disco moderado, snapshots enxutos e tráfego baixo, espera-se um custo mensal de **baixo valor** em comparação com manter infraestrutura própria, mas o número final depende sobretudo de região e tamanho da instância. A decisão correta é: escolher o menor tamanho que atenda, ligar os alertas de orçamento no mesmo dia e revisar a fatura real na primeira semana para corrigir a estimativa.

---

## 10. Segurança e hardening

Checklist de segurança da fase inicial:

- [ ] Root com MFA, sem access keys, senha em cofre e uso apenas emergencial.
- [ ] Pessoas com acesso individual, MFA e menor privilégio; nenhum usuário compartilhado.
- [ ] CloudTrail ativo e contatos alternativos da conta configurados.
- [ ] Security group sem SSH aberto; administração por Session Manager.
- [ ] IMDSv2 obrigatório na instância; role da EC2 com permissões mínimas.
- [ ] Volume EBS criptografado; snapshots criptografados.
- [ ] HTTPS válido no painel, redirecionamento de HTTP, cookies seguros e SSO com redirect URLs exatas.
- [ ] Segredos no Parameter Store/Secrets Manager; nenhum segredo em Git, Slack, Trello ou log.
- [ ] Sistema e dependências atualizados; rotina de patch definida.
- [ ] Aplicação rodando com usuário dedicado, sem root, com permissões mínimas de arquivo.
- [ ] Backup automático ativo e restauração testada.
- [ ] Alarmes de disponibilidade, disco, memória e custo ativos e com destinatário real.
- [ ] Revisão de acessos de GitHub, Trello, Slack, Discord e AWS quando alguém entrar/sair do projeto.
- [ ] Procedimento de resposta a vazamento de token: revogar/rotacionar no Discord, trocar no cofre, reiniciar, validar e registrar o incidente.

Pontos de atenção específicos do bot: permissões do bot no Discord devem ser as mínimas para as funções atuais; o ajuste de OAuth2 da URL de convite deve ser feito por quem administra a aplicação no Developer Portal e testado em servidor controlado antes de divulgar.

---

## 11. Passo a passo de configuração do ambiente

> Ordem pensada para executar do zero até a aplicação no ar e validada. Não pular as etapas de IAM, orçamento e backup “para depois”: é justamente o depois que costuma não acontecer.

### Fase A — Conta e governança

1. Confirmar quem detém a conta AWS, e-mail root, guardiões do root e aprovadores de custo (Sr. Cléo/Mabel).
2. Ativar MFA no root, guardar senha/MFA em cofre, remover access keys de root se existirem e configurar contatos alternativos.
3. Ativar CloudTrail e definir onde os logs de auditoria ficam e por quanto tempo.
4. Criar grupos/papéis de acesso humano com MFA e menor privilégio (seção 3). Testar login de cada responsável sem usar root.
5. Criar AWS Budget mensal com alertas e destinatários aprovados.
6. Definir padrão de tags e convenção de nomes (`sophia-<ambiente>-<recurso>`).

### Fase B — Rede e instância

7. Escolher e registrar a região AWS.
8. Criar/usar VPC dedicada, subnet pública inicial e security group `sg-sophia-app` conforme seção 2.3.
9. Criar a role `role-sophia-ec2` com Systems Manager, leitura dos segredos do prefixo da Sophia e escrita de logs.
10. Lançar a EC2 com AMI atual, tamanho validado pela medição da VM local, volume EBS gp3 criptografado, IMDSv2 obrigatório, role associada e tags.
11. Associar Elastic IP e registrar o endereço no documento operacional/card.
12. Validar acesso por Session Manager. Só então garantir que não há regra SSH aberta.

### Fase C — Sistema e runtime

13. Atualizar o sistema operacional e reiniciar se necessário.
14. Criar usuário de serviço `sophia` e layout de diretórios da seção 4.2.
15. Instalar runtimes nas versões do projeto (Python/Node) ou Docker, conforme a decisão da seção 4.4.
16. Instalar/configurar reverse proxy (Caddy ou Nginx) apontando para a aplicação local, ainda sem tráfego público definitivo se o domínio não estiver pronto.
17. Configurar logs e CloudWatch Agent (memória/disco/logs), com retenção definida.

### Fase D — Segredos e aplicação

18. Mapear segredos/configurações da seção 5.4 e cadastrá-los no Parameter Store/Secrets Manager com prefixo do ambiente.
19. Obter o código da release escolhida do repositório `mabgeek/sophia-assistente-mabgeek` em pasta de release nova.
20. Instalar dependências, gerar build do front-end e preparar migrações/dados, se existirem.
21. Criar units do systemd ou `compose.yaml` para bot e painel, com restart automático e usuário dedicado.
22. Subir os serviços em modo controlado e validar logs, health check local, conexão do bot ao Discord e login/SSO do painel por endereço temporário seguro.
23. Corrigir permissões do bot no Discord para o mínimo necessário e validar comandos principais em servidor/canal de teste.

### Fase E — Domínio, HTTPS e abertura

24. Apontar DNS do domínio/subdomínio aprovado para o Elastic IP.
25. Emitir certificado HTTPS, forçar redirecionamento e validar cookies/SSO com as URLs finais.
26. Atualizar redirect URLs do OAuth/SSO Discord e, se aplicável, a URL de convite do bot após o ajuste de OAuth2.
27. Abrir/confirmar apenas 80/443 no security group; confirmar que portas da aplicação e banco não estão públicas.
28. Teste de aceitação: painel abre em HTTPS, login funciona, bot responde, embeds/SSO funcionam nos fluxos combinados e logs não vazam segredo.

### Fase F — Backup, alarmes e operação

29. Ativar snapshots automáticos via Data Lifecycle Manager com retenção registrada.
30. Fazer snapshot manual pós-go-live e testar restauração em recurso temporário; apagar o temporário depois.
31. Criar alarmes da seção 8.2 e testar notificação para os responsáveis.
32. Registrar runbook curto: como reiniciar bot/painel, como fazer deploy, como fazer rollback, onde estão logs, segredos, backup e quem acionar.
33. Criar/atualizar cards de infraestrutura no Trello usando template do backlog, classificação por jornada e URGENTE quando prioridade alta, conforme orientação do Nones — assim que o quadro estiver acessível ao Paulo.
34. Revisar custo real após 24–72 horas e novamente no fechamento da primeira semana; ajustar tamanho/retenção se necessário.
35. Agendar revisão de acessos e de patch; registrar responsáveis e datas.

### Checklist rápido de go-live (subir hoje no EC2)

- [ ] Root protegido com MFA e sem access keys; admins com MFA.
- [ ] Budget com alerta ativo antes de deixar recurso ligado.
- [ ] EC2 com role mínima, IMDSv2, EBS criptografado e tags.
- [ ] Security group só com 80/443 públicas; sem SSH aberto; Session Manager testado.
- [ ] Segredos no cofre; token do Discord fora de Git/Slack/Trello.
- [ ] Bot e painel sob systemd/Compose com restart automático.
- [ ] HTTPS válido ou plano imediato com responsável e prazo para o domínio/certificado.
- [ ] Health check, logs e alarmes básicos funcionando.
- [ ] Snapshot inicial feito e procedimento de rollback conhecido.
- [ ] Versão implantada, responsáveis e pendências registrados para a equipe.

---

## 12. Riscos, decisões pendentes e próximos passos

### 12.1 Riscos principais

| Risco | Impacto | Mitigação nesta arquitetura |
|---|---|---|
| Instância única cair | Bot/painel fora do ar até recuperar | Alarmes, snapshot, runbook, rollback e caminho de evolução para ALB/2 instâncias |
| Token do Discord vazar | Terceiro controla o bot | Cofre de segredos, menor privilégio, rotação imediata se vazar |
| Conta AWS comprometida | Custo, perda de dados e de controle | MFA, root protegido, menor privilégio, CloudTrail |
| Custo esquecido | Fatura surpresa | Budgets, tags, revisão semanal inicial e limpeza de recursos |
| Disco encher | Aplicação para e logs se perdem | Alarme de disco, rotação de logs, retenção de snapshots |
| Deploy quebrar produção | Indisponibilidade e retrabalho | Release versionada, health check, rollback testado, CI/CD futuro |
| Acesso concentrado em uma pessoa | Equipe trava em emergência | Guardiões do root, grupos IAM, runbook e contatos alternativos |
| Dados só no disco local | Perda de dados se o volume falhar | Snapshot automático, backup lógico quando houver banco, teste de restauração |

### 12.2 Tabela de decisões pendentes

| # | Decisão | Responsável sugerido | Por que importa | Prazo sugerido |
|---|---|---|---|---|
| 1 | Região AWS definitiva | Sr. Cléo + Paulo | Latência, custo e onde os recursos nascem | Antes de criar recursos definitivos |
| 2 | Domínio/subdomínio do painel e quem controla o DNS | Sr. Cléo/Mabel | HTTPS, SSO e URL pública | Antes do go-live público |
| 3 | Tamanho da instância e do volume EBS | Paulo, com medição da VM local | Custo versus folga de CPU/RAM/disco | No lançamento da EC2 |
| 4 | Orçamento mensal aprovado e destinatários dos alertas | Sr. Cléo/Mabel | Guardrail de custo | No primeiro dia |
| 5 | Quem detém root, admins IAM e aprovadores de custo | Sr. Cléo/Mabel | Segurança e continuidade | No primeiro dia |
| 6 | Banco de dados: existe? qual? fica onde? | Dohko + Paulo | Backup, rede e evolução para RDS | Antes de migrar dados |
| 7 | Arquivos/anexos: disco local, S3 ou serviço atual? | Dohko + Paulo | Backup e crescimento | Antes do go-live definitivo |
| 8 | systemd ou Docker Compose como padrão | Paulo + Dohko | Deploy, rollback e manutenção | Antes do primeiro deploy |
| 9 | Parameter Store ou Secrets Manager | Paulo | Segredos e rotação | Antes de cadastrar segredos |
| 10 | Escrita/admin do Paulo no GitHub e quadro Trello acessível | Sr. Cléo/Mabel | Deploy, cards e acompanhamento | Imediato |
| 11 | Responsável e token do Sonar | Dohko/Paulo | Qualidade no CI | Com o CI/CD |
| 12 | Ajuste OAuth2 da URL de convite do bot | Admin da aplicação Discord | Convite público funcionando | Antes de divulgar o bot |
| 13 | Tráfego esperado e necessidade de alta disponibilidade | Nones/Michel + Sr. Cléo | Define quando sair de instância única | Primeira revisão pós-go-live |
| 14 | Janela de manutenção e quem é acionado em incidente | Nones + Paulo | Operação sem improviso | Primeira semana |

### 12.3 Próximos passos recomendados

1. Sr. Cléo/Mabel confirmam conta, região, orçamento, guardiões de acesso e domínio.
2. Paulo mede a VM local, escolhe tamanho inicial e executa as fases A–F com registro de cada recurso criado.
3. Dohko confirma dados/banco/arquivos e o comportamento esperado do bot/painel para o teste de aceitação.
4. Assim que Trello e GitHub estiverem liberados, criar os cards de infraestrutura no padrão do Nones e transformar este documento em cards executáveis.
5. Depois da primeira semana em EC2, revisar custo, CPU/RAM/disco, logs e incidentes; só então decidir RDS, ALB, S3 ou CI/CD completo.

---

## 13. Fontes oficiais consultadas

- AWS — Boas práticas do usuário root: https://docs.aws.amazon.com/IAM/latest/UserGuide/root-user-best-practices.html
- AWS Well-Architected, pilar de segurança — proteger o usuário root: https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/sec_securely_operate_aws_account.html
- AWS Systems Manager Session Manager: https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager.html
- Amazon EC2 — regras de security group por caso de uso: https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/security-group-rules-reference.html
- Amazon VPC — regras de security group: https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html
- AWS Cost Management — gerenciar custos com AWS Budgets: https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html
- Amazon EBS — políticas padrão do Data Lifecycle Manager: https://docs.aws.amazon.com/ebs/latest/userguide/default-policies.html
- AWS Actions — configurar credenciais AWS no GitHub Actions com OIDC: https://github.com/aws-actions/configure-aws-credentials

> Observação: preços não foram fixados neste documento. Antes de aprovar orçamento ou tamanho definitivo, validar na calculadora oficial de preços da AWS para a região escolhida e conferir o custo real no Cost Explorer nos primeiros dias.

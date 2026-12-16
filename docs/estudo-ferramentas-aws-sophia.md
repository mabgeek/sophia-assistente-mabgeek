# Estudo das ferramentas AWS para a Sophia Bot (MAB GEEK)

> Estudo pedido pelo Sr. Cléo para contribuir melhor com a Sophia Bot.
> Contexto conhecido: bot Discord + painel web, back-end Python, front-end TypeScript, subindo para EC2. Itens não confirmados do projeto (domínio, região, tamanho de instância, banco de dados, orçamento, tráfego) são tratados como **a confirmar**, não como fato.
> Prioridades: **Agora** = usar já no estágio EC2 enxuto; **Depois** = quando houver dor concreta; **Só se escalar** = só com escala/equipe/complexidade que justifique.

## Como ler este estudo

A AWS tem centenas de serviços. Arquiteto de infraestrutura não usa todos: conhece o catálogo para escolher o mínimo bem feito e saber o caminho de evolução sem retrabalho. A régua é o AWS Well-Architected Framework, com seis pilares: excelência operacional, segurança, confiabilidade, eficiência de performance, otimização de custos e sustentabilidade.

Regras práticas para a Sophia agora:

1. **Uma EC2 bem cuidada vence dez serviços mal cuidados.** Complexidade é custo e risco.
2. **Gerenciado quando tira trabalho repetitivo** (backup, certificado, segredo, log); manual só onde dá controle necessário.
3. **Segurança e custo desde o dia 1**: IAM/MFA, segredos fora do Git, Budgets, tags.
4. **Toda adoção nova precisa de gatilho**: dor medida, não moda. Ex.: ALB quando houver mais de uma instância; SQS quando houver fila real.
5. **Preço exato só na calculadora AWS** com região/tamanho definidos; aqui o custo é qualitativo.

## 1. Computação

| Ferramenta | O que é | Quando usar | Quando NÃO usar na Sophia agora | Custo/risco | Prioridade |
|---|---|---|---|---|---|
| **Amazon EC2** | Servidor virtual redimensionável | Bot + painel em processo contínuo, controle total do SO | — é a base atual | Custo fixo por hora; risco é dimensionar errado e esquecer patch/backup | **Agora** |
| EC2 Auto Scaling | Adiciona/remove instâncias por demanda | Painel com tráfego variável e app sem estado local | Bot Discord mantém conexão; escalar sem desenho duplica bot | Custo variável; complexidade alta | Só se escalar |
| EC2 Spot | Capacidade ociosa com desconto, pode ser interrompida | Jobs tolerantes a falha (build, processamento) | Bot/painel em produção | Barato, mas interrupção é certa | Só se escalar |
| Amazon Lightsail | VPS simples preço previsível | Projeto pequeno sem integração AWS profunda | Já estamos em EC2 com caminho de evolução | Previsível; menos flexível | Depois (alternativa) |
| AWS Elastic Beanstalk | Deploy web gerenciado sobre EC2 | App web Python/Node sem querer gerenciar servidor | Bot processo contínuo + painel juntos fogem do modelo | Esconde EC2, mas limita controle | Depois |
| AWS Lambda | Código por evento, sem servidor | Webhooks, tarefas agendadas, APIs esporádicas | Bot Discord precisa conexão persistente (gateway) | Paga por execução; cold start/limites | Depois (complemento) |
| Amazon ECS + Fargate | Contêineres gerenciados sem gerenciar host | Quando painel/bot virarem imagens e houver >1 serviço | Hoje 1 EC2 resolve; migrar exige pipeline de imagem | Custo por tarefa; curva de aprendizado | Depois |
| Amazon EKS | Kubernetes gerenciado | Muitos serviços, equipe com cultura K8s | Excesso total para 1 bot + painel | Custo + complexidade altos | Só se escalar |
| Amazon ECR | Registro de imagens de contêiner | Junto com ECS/EKS/CodeBuild | Sem contêiner em produção ainda | Baixo | Depois |
| AWS Batch | Processamento em lote em escala | Renderização/ETL pesado em massa | Sem esse perfil hoje | Variável | Só se escalar |
| EC2 Image Builder | Imagens de servidor padronizadas | Frota de EC2 repetível | 1 instância: documentar setup basta | Baixo | Só se escalar |

**Leitura para a Sophia:** EC2 agora; Lambda como complemento futuro para webhooks/jobs; ECS/Fargate é o próximo degrau natural se o painel crescer; EKS só com equipe e escala que paguem a complexidade.

## 2. Rede e entrega

| Ferramenta | O que é | Quando usar | Quando NÃO usar agora | Custo/risco | Prioridade |
|---|---|---|---|---|---|
| **Amazon VPC** | Rede privada isolada, subnets, rotas | Sempre: é onde a EC2 vive | — | Grátis; erro de desenho expõe recurso | **Agora** |
| **Security Groups** | Firewall por recurso | Liberar só HTTPS do painel; nada de SSH aberto | — | Grátis; regra aberta = risco | **Agora** |
| **Elastic IP** | IP público fixo | Apontar DNS estável para EC2 | Se houver ALB, IP fixo perde sentido | Pequeno; esquecido sem uso cobra | **Agora** |
| **Amazon Route 53** | DNS gerenciado + health checks | Domínio do painel na AWS | Se DNS já está bem em outro provedor, migrar sem pressa | Baixo por zona/consulta | **Agora/Depois** |
| AWS Certificate Manager (ACM) | Certificados TLS gratuitos gerenciados | HTTPS no ALB/CloudFront/API Gateway | Certificado direto na EC2 (Let's Encrypt) não usa ACM | Grátis p/ serviços AWS | Depois |
| Elastic Load Balancing (ALB) | Balanceador HTTP/HTTPS multi-AZ | >1 instância, health check, TLS centralizado | 1 EC2 só: custo sem ganho | Custo fixo mensal relevante p/ projeto pequeno | Depois |
| Amazon CloudFront | CDN global, cache na borda | Painel com usuários distantes, assets estáticos | Poucos usuários locais: ganho pequeno | Paga por tráfego; config de cache errada vaza página | Depois |
| Amazon API Gateway | Porta de entrada p/ APIs (REST/HTTP/WebSocket) | API pública versionada, throttling, chaves | Painel servido direto da EC2 | Por requisição; desenho de API é compromisso | Depois |
| AWS Global Accelerator | Anycast p/ performance global | Usuários em vários continentes, app sensível a latência | Público regional | Custo fixo | Só se escalar |
| AWS PrivateLink / VPC Endpoints | Acesso privado a serviços AWS | Tirar tráfego da internet, redes privadas | 1 EC2 pública simples | Por endpoint/hora | Só se escalar |
| AWS Transit Gateway / VPN / Direct Connect | Conectar VPCs e on-premises | Várias contas/VPCs ou escritório ligado | Sem essa necessidade | Custo e operação | Só se escalar |
| AWS WAF | Firewall de aplicação web | Painel público sofrendo abuso/bot | Antes de ter ALB/CloudFront onde acoplar | Por regra/requisição | Depois |
| AWS Shield Standard | Proteção DDoS L3/L4 automática | Sempre, já vem ligado | — | Sem custo extra | **Agora** |
| AWS Shield Advanced | DDoS avançado + suporte dedicado | Alvo frequente de ataque grande | Custo alto p/ estágio atual | Alto | Só se escalar |
| AWS Network Firewall / Firewall Manager | Firewall de rede e gestão central | Muitas contas/VPCs, compliance | 1 VPC simples | Custo/complexidade | Só se escalar |

**Leitura:** VPC + security groups enxutos + Elastic IP + Shield Standard agora. ALB+ACM é o passo quando houver segunda instância ou exigência de disponibilidade. CloudFront para assets do painel quando houver público.

## 3. Armazenamento

| Ferramenta | O que é | Quando usar | Quando NÃO usar agora | Custo/risco | Prioridade |
|---|---|---|---|---|---|
| **Amazon EBS** | Disco da EC2, snapshots | Disco do sistema/dados da instância | Guardar arquivo que precisa sobreviver à instância sem snapshot | Por GB; snapshot esquecido acumula | **Agora** |
| **Amazon S3** | Objetos (arquivos) duráveis, versionamento, lifecycle | Backup, uploads, embeds/imagens, artefatos de deploy, site estático | Banco de dados transacional | Barato; bucket público por erro é clássico vazamento | **Agora** |
| S3 Glacier / classes frias | Arquivo de longo prazo barato | Backup antigo, retenção longa | Dado acessado com frequência (recuperação lenta/cara) | Muito barato guardar, caro recuperar | Depois |
| Amazon EFS | Arquivos compartilhados NFS gerenciado | Várias instâncias lendo/escrevendo mesmos arquivos | 1 EC2: EBS basta | Mais caro que EBS | Só se escalar |
| Amazon FSx | Arquivos Windows/Lustre/NetApp | Legado Windows ou HPC | Sem esse perfil | Custo/complexidade | Só se escalar |
| AWS Storage Gateway / DataSync / Transfer Family | Ponte on-premises ↔ AWS, SFTP gerenciado | Migrar arquivos de servidor local | Migração pontual se faz com CLI | Variável | Depois |

**Leitura:** EBS com snapshot + S3 para backup/artefatos/uploads é o par certo agora. Arquivo de usuário nunca só no disco da EC2.

## 4. Banco de dados

> Onde ficam os dados da Sophia é **a confirmar**. A escolha abaixo depende disso.

| Ferramenta | O que é | Quando usar | Quando NÃO usar agora | Custo/risco | Prioridade |
|---|---|---|---|---|---|
| Banco na própria EC2 (ex.: SQLite/Postgres local) | Simples, junto da app | Começo, volume pequeno, backup disciplinado | Quando perda da instância = perda de dados | Barato; risco operacional todo nosso | **Agora** (se for o caso) |
| **Amazon RDS** | Relacional gerenciado (Postgres/MySQL...), backup e Multi-AZ | Dados relacionais sérios, sair do disco da EC2 | Se ainda não há modelo relacional definido | Custo fixo; Multi-AZ dobra | **Depois** (provável) |
| Amazon Aurora | Relacional compatível Postgres/MySQL de alta performance | Escala/leitura intensa relacional | Começo: RDS comum basta | Mais caro | Só se escalar |
| Amazon DynamoDB | NoSQL chave-valor serverless | Acesso por chave em escala, sessões, contadores | Consultas relacionais/relatórios ad-hoc | Por requisição; modelagem errada trava | Depois |
| Amazon ElastiCache (Redis/Valkey/Memcached) | Cache em memória gerenciado | Cache de leitura, sessão, fila leve, rate limit | Antes de medir gargalo de banco | Custo fixo por nó | Depois |
| Amazon DocumentDB | Documento compatível MongoDB | App já em MongoDB querendo gerenciado | Sem uso de Mongo confirmado | Custo fixo | Só se escalar |
| Amazon Neptune | Banco de grafos | Relações complexas (rede social, recomendação) | Sem caso de grafo | Custo/complexidade | Só se escalar |
| Amazon Redshift / Athena / Glue | Analytics e consulta em data lake | Relatórios sobre grandes volumes no S3 | Operação do bot não é analytics | Variável | Só se escalar |
| Amazon OpenSearch | Busca e logs pesquisáveis | Busca textual forte, análise de logs em escala | CloudWatch Logs resolve o começo | Custo fixo relevante | Só se escalar |

**Leitura:** confirmar onde estão os dados; caminho típico é sair do disco para RDS quando o dado virar crítico, DynamoDB só com padrão de acesso por chave claro, cache só com gargalo medido.

## 5. Segurança e identidade

| Ferramenta | O que é | Quando usar | Quando NÃO usar agora | Custo/risco | Prioridade |
|---|---|---|---|---|---|
| **AWS IAM** | Usuários, grupos, roles, políticas | Sempre: menor privilégio, role p/ EC2 | Chave de acesso longa dentro da EC2 | Grátis; política ampla é o maior risco | **Agora** |
| **MFA + proteção do root** | Segundo fator; root só p/ emergência | Sempre, dia 1 | — | Grátis | **Agora** |
| **IAM Identity Center** | Login centralizado SSO p/ equipe | Várias pessoas/contas | Equipe pequena pode começar com IAM bem feito | Grátis | Depois |
| **AWS Systems Manager Session Manager** | Acesso à EC2 sem SSH aberto | Administrar EC2 com auditoria | — | Baixo | **Agora** |
| **Parameter Store (SecureString)** | Configuração e segredos hierárquicos | Token Discord e configs por ambiente | Rotação automática complexa pede Secrets Manager | Standard gratuito/barato | **Agora** |
| **AWS Secrets Manager** | Segredos com rotação automática | Credencial de banco com rotação | Segredo que não rotaciona sozinho (token Discord) pode ficar no Parameter Store | Por segredo/mês | **Agora/Depois** |
| **AWS KMS** | Chaves de criptografia gerenciadas | Criptografar segredos, EBS, S3 com controle | — vem embutido em vários serviços | Por chave/uso | **Agora** |
| **AWS CloudTrail** | Auditoria de quem fez o quê na conta | Sempre ligado | — | Básico grátis; logs extras custam | **Agora** |
| Amazon GuardDuty | Detecção de ameaça inteligente | Conta em produção com dados | — custo pequeno perto do risco | Por volume analisado | Depois |
| AWS Security Hub / Inspector / Macie | Postura, vulnerabilidade, dado sensível em S3 | Maturidade de segurança, compliance | Antes do básico (IAM, patch, backup) estar feito | Por checagem/recurso | Depois |
| AWS Config | Histórico e regras de conformidade de recursos | Governança multi-conta | 1 conta pequena: revisar manualmente | Por regra/recurso | Só se escalar |
| Amazon Cognito | Login de usuários finais (SSO, MFA) | Painel com cadastro próprio | Painel já usa SSO Discord (confirmar) | Por usuário ativo | Depois |
| AWS Artifact / Audit Manager | Relatórios de compliance | Cliente exigindo evidência formal | Sem exigência formal | — | Só se escalar |

**Leitura:** IAM/MFA/root protegido, Session Manager sem SSH, segredos no Parameter Store/Secrets Manager, KMS e CloudTrail são o pacote mínimo inegociável.

## 6. Observabilidade

| Ferramenta | O que é | Quando usar | Quando NÃO usar agora | Custo/risco | Prioridade |
|---|---|---|---|---|---|
| **Amazon CloudWatch** | Métricas, logs, alarmes, dashboards | CPU/disco/memória, log da app, alarme de queda | Log sem retenção vira custo silencioso | Por métrica/log; definir retenção | **Agora** |
| CloudWatch Agent | Memória/disco/processo dentro da EC2 | EC2 não mostra memória sem agente | — | Baixo | **Agora** |
| **Amazon SNS** (alertas) | Notificação p/ e-mail/assinantes | Alarme CloudWatch avisar equipe | — | Baixo | **Agora** |
| AWS X-Ray | Tracing distribuído | Vários serviços, achar onde demora | Monólito em 1 EC2: log estruturado basta | Por trace | Só se escalar |
| CloudWatch Synthetics / RUM | Teste sintético e experiência real do usuário | Painel crítico com SLA | Começo: health check simples | Por execução | Depois |
| Amazon Managed Grafana/Prometheus | Dashboards/métricas open source gerenciados | Equipe já vive em Grafana/Prometheus | CloudWatch resolve o estágio atual | Custo fixo | Só se escalar |

**Leitura:** CloudWatch + agente + alarmes básicos (queda, disco, CPU, erro) + SNS. Sem isso, ninguém sabe que caiu.

## 7. Deploy e CI/CD

| Ferramenta | O que é | Quando usar | Quando NÃO usar agora | Custo/risco | Prioridade |
|---|---|---|---|---|---|
| **GitHub Actions + OIDC p/ AWS** | CI/CD no GitHub sem chave longa | Repo já está no GitHub; deploy p/ EC2/S3 | — | Minutos de build; OIDC evita segredo | **Agora/Depois** |
| AWS CodeBuild | Build gerenciado | Build dentro da AWS, sem GitHub Actions | Duplicar pipeline que já existe no GitHub | Por minuto | Depois |
| AWS CodePipeline | Orquestra build/test/deploy | Pipeline todo AWS | Idem | Por pipeline | Depois |
| AWS CodeDeploy | Deploy p/ EC2/Lambda/ECS com rollback | Deploy controlado na EC2, canário | Script simples bem feito pode bastar no começo | Baixo | Depois |
| **AWS CloudFormation** | Infraestrutura como código (IaC) declarativa | Recriar ambiente igual, revisar mudança | — mesmo pequeno, vale registrar | Grátis; stack mal feita trava recurso | **Depois** |
| **AWS CDK** | IaC em código (TypeScript/Python) | Equipe TS/Python prefere código a YAML | Aprender CDK + AWS ao mesmo tempo atrasa | Grátis | Depois |
| AWS SAM | IaC focado serverless | Lambda/API Gateway | App em EC2 | Grátis | Só se escalar |
| Amazon CodeArtifact | Repositório de pacotes privado | Pacotes internos Python/TS | Sem pacote interno ainda | Baixo | Só se escalar |
| AWS Amplify | Front-end web gerenciado + CI | Painel/front estático com deploy automático | Painel acoplado ao back na EC2 | Por build/hosting | Depois |
| AWS App Runner | Contêiner web gerenciado simples | API/painel em contêiner sem gerenciar ECS | Bot processo contínuo não é web request | Por uso | Depois |

**Leitura:** pipeline no GitHub com OIDC, artefato versionado, rollback conhecido; IaC (CloudFormation ou CDK) quando o ambiente estabilizar, para não depender de clique no console. Sonar entra no pipeline como qualidade, fora da AWS.

## 8. Mensageria e eventos

| Ferramenta | O que é | Quando usar | Quando NÃO usar agora | Custo/risco | Prioridade |
|---|---|---|---|---|---|
| Amazon SQS | Fila durável ponto a ponto, DLQ | Jobs assíncronos, desacoplar bot de tarefas pesadas | Sem fila real: chamada direta é mais simples | Por requisição, barato | Depois |
| Amazon SNS | Pub/sub fan-out p/ vários assinantes | Avisar vários sistemas do mesmo evento | 1 consumidor só: SQS ou direto | Baixo | Depois |
| Amazon EventBridge | Barramento de eventos + agendamento | Reagir a eventos AWS/app, cron gerenciado | Cron simples na EC2 resolve o começo | Por evento | Depois |
| AWS Step Functions | Orquestração de workflow com estado | Processo multi-etapa com retry/aprovação | Fluxo linear simples no código | Por transição | Só se escalar |
| Amazon Kinesis / MSK (Kafka) | Streaming de eventos em volume | Telemetria/eventos em massa tempo real | Volume do bot não pede | Custo/complexidade | Só se escalar |
| Amazon SES | E-mail transacional | E-mail do painel (convite, reset) | Sem envio de e-mail confirmado | Por e-mail | Depois |
| Amazon Pinpoint / End User Messaging | SMS/push/campanhas | Notificação multicanal em escala | Discord já é o canal | Variável | Só se escalar |
| Amazon MQ | Broker RabbitMQ/ActiveMQ gerenciado | Legado AMQP/JMS | Nascer já em SQS/SNS | Custo fixo | Só se escalar |

**Leitura:** nada disso é pré-requisito. SQS é o primeiro quando aparecer trabalho assíncrono real (ex.: processar imagem/relatório sem travar o bot).

## 9. IA e ML

| Ferramenta | O que é | Quando usar | Quando NÃO usar agora | Custo/risco | Prioridade |
|---|---|---|---|---|---|
| Amazon Bedrock | Modelos de IA generativa via API | Resposta inteligente, resumo, classificação no bot | Sem caso de produto definido e orçamento | Por token; precisa guardrail de custo/conteúdo | Depois |
| Amazon Rekognition | Visão computacional pronta | Moderação de imagem, reconhecer conteúdo | Sem demanda de imagem | Por imagem | Depois |
| Amazon Transcribe / Polly | Áudio→texto / texto→voz | Comando de voz, acessibilidade | Sem caso de voz | Por minuto/caractere | Depois |
| Amazon Comprehend / Translate / Lex | Texto: sentimento, tradução, chatbot | Análise de mensagens, i18n, diálogo | Discord já é a interface | Por uso | Só se escalar |
| Amazon SageMaker | Treinar/servir modelo próprio | ML próprio com dados e equipe | Usar modelo pronto (Bedrock) antes | Custo/complexidade altos | Só se escalar |
| Amazon Kendra / OpenSearch vetorial | Busca inteligente/RAG | Base de conhecimento consultável | Sem base de conteúdo definida | Custo fixo | Só se escalar |

**Leitura:** IA entra por caso de produto com orçamento e limite de uso, nunca por curiosidade em produção. Bedrock é a porta de entrada; treinar modelo próprio é outro projeto.

## 10. Custo e governança

| Ferramenta | O que é | Quando usar | Quando NÃO usar agora | Custo/risco | Prioridade |
|---|---|---|---|---|---|
| **AWS Budgets** | Orçamento com alertas | Sempre: teto mensal com aviso 50/80/100% | — | Baixo | **Agora** |
| **Tags de custo** | Rotular recurso por projeto/ambiente | Sempre: saber o que é da Sophia | — | Grátis; sem disciplina não funciona | **Agora** |
| **AWS Cost Explorer** | Análise e previsão de custo | Revisão mensal, achar desperdício | — | Básico grátis | **Agora** |
| Cost Anomaly Detection | Alerta de gasto fora do padrão | Conta em produção | — | Baixo | Depois |
| AWS Compute Optimizer | Recomendação de tamanho EC2/EBS/Lambda | Depois de semanas de métrica | Sem histórico, recomendação é chute | Grátis | Depois |
| AWS Trusted Advisor | Checagens custo/segurança/performance | Revisão periódica | Parte das checagens pede plano de suporte | Depende do plano | Depois |
| Savings Plans / Reserved Instances | Desconto por compromisso de uso | Uso estável e previsível por 1–3 anos | Começo instável: compromisso vira desperdício | Desconto x rigidez | Só se escalar |
| AWS Organizations | Várias contas sob gestão central | Separar produção/dev, vários projetos | 1 projeto/1 conta no começo | Grátis | Só se escalar |
| AWS Control Tower | Landing zone multi-conta pronta | Empresa padronizando muitas contas | Excesso p/ 1 projeto | Custo de serviços envolvidos | Só se escalar |
| AWS Service Catalog / Proton | Catálogo de infra aprovada p/ equipes | Muitas equipes provisionando | Equipe única | Complexidade | Só se escalar |
| AWS Health Dashboard | Eventos AWS que afetam a conta | Acompanhar incidente/manutenção AWS | — | Grátis | **Agora** |

**Leitura:** Budgets + tags + Cost Explorer desde o primeiro dia. Compromisso de desconto só com uso estável medido.

## 11. Backup e recuperação de desastre (DR)

| Ferramenta | O que é | Quando usar | Quando NÃO usar agora | Custo/risco | Prioridade |
|---|---|---|---|---|---|
| **Snapshots EBS** | Foto do disco, restaurável | Backup da EC2, antes de mudança grande | Snapshot sem teste de restauração é esperança | Por GB guardado | **Agora** |
| **AWS Backup** | Backup centralizado com política/retenção | EC2/RDS/EFS/DynamoDB num lugar só | 1 recurso só: snapshot agendado basta | Por backup guardado | **Agora/Depois** |
| S3 Versioning + Lifecycle | Versões e expiração automática | Backup/arquivo no S3 | — | Baixo | **Agora** |
| RDS Automated Backup / Multi-AZ | Backup e failover do banco | Quando houver RDS em produção | Sem RDS ainda | Multi-AZ dobra custo | Depois |
| AWS Elastic Disaster Recovery | Réplica contínua p/ outra região | RTO/RPO curtos exigidos | Custo/complexidade p/ estágio atual | Por servidor replicado | Só se escalar |
| Multi-região ativa | App rodando em 2+ regiões | Usuário global + SLA duro | Operação dobra | Alto | Só se escalar |

**Leitura:** snapshot + cópia no S3 + **teste de restauração** é o DR proporcional agora. Definir RTO/RPO simples: quanto tempo pode ficar fora e quantos dados pode perder.

## 12. Outros que o arquiteto conhece (não adotar sem gatilho)

| Ferramenta | Para quê | Gatilho na Sophia |
|---|---|---|
| AWS IoT Core | Dispositivos IoT | Produto com hardware |
| Amazon Location / Chime / Connect | Mapas, reunião, contact center | Caso de produto específico |
| AWS Amplify / AppSync | App web/mobile, GraphQL gerenciado | Front desacoplado com API GraphQL |
| Amazon Athena/Glue/QuickSight | Analytics e BI | Relatório sobre dados acumulados |
| AWS Migration Hub / DMS / MGN | Migração de servidor/banco | Trazer sistema legado p/ AWS |
| Amazon WorkSpaces / AppStream | Desktop/app virtual | Equipe remota com app pesado |
| AWS Outposts / Local Zones / Wavelength | AWS fora da região | Latência extrema local comprovada |

## Matriz de decisão rápida

| Pergunta | Se sim | Se não |
|---|---|---|
| Precisa processo contínuo (bot)? | EC2 (ou ECS depois) | Lambda/API Gateway podem bastar |
| Mais de uma instância ou SLA de disponibilidade? | ALB + Auto Scaling + Multi-AZ | 1 EC2 + Elastic IP + snapshot |
| Dado crítico fora do disco? | RDS ou DynamoDB conforme padrão de acesso | Banco local com backup disciplinado |
| Arquivo/upload/backup? | S3 com versionamento | EBS apenas |
| Trabalho assíncrono pesado? | SQS + worker | Chamada direta |
| Público global / assets pesados? | CloudFront | Servir da EC2/ALB |
| Equipe/contas crescendo? | Organizations + Identity Center | IAM bem feito numa conta |
| Uso estável medido por meses? | Avaliar Savings Plans | On-demand e right-sizing |
| IA no produto com orçamento? | Bedrock com limites | Não ligar IA em produção |

## Roadmap de adoção por estágio

**Estágio 1 — Agora (EC2 enxuto):** VPC, security groups, Elastic IP, IAM/MFA/root protegido, Session Manager, Parameter Store/Secrets Manager, KMS, CloudTrail, EBS+snapshot, S3, CloudWatch+agente+alarmes+SNS, Budgets+tags+Cost Explorer, Shield Standard, Route 53 se o domínio for p/ AWS.

**Estágio 2 — Depois (primeira dor real):** GitHub Actions+OIDC com rollback, IaC (CloudFormation/CDK), RDS quando dado sair do disco, ALB+ACM quando houver 2ª instância, CloudFront p/ painel/assets, SQS p/ jobs, GuardDuty, AWS Backup centralizado, Compute Optimizer com histórico.

**Estágio 3 — Só se escalar:** ECS/Fargate ou Auto Scaling multi-AZ, ElastiCache, WAF, Organizations/Identity Center, Savings Plans com uso estável, Bedrock com caso de produto, DR multi-região conforme RTO/RPO.

## Conclusão para o Sr. Cléo e equipe

A Sophia não precisa de mais serviços agora; precisa dos serviços certos bem configurados: EC2 seguro, segredo protegido, backup testado, alarme que avisa e orçamento com teto. O catálogo acima é o mapa para evoluir sem retrabalho quando cada gatilho aparecer — e para não pagar complexidade antes da hora.

## Fontes oficiais AWS

- AWS Well-Architected Framework — definições e pilares: https://docs.aws.amazon.com/wellarchitected/latest/framework/definitions.html
- Choosing an AWS compute service (Decision Guides): https://docs.aws.amazon.com/decision-guides/latest/decision-guides/choosing-aws-compute-service.html
- Serviços de computação (visão geral AWS, pt-BR): https://docs.aws.amazon.com/pt_br/whitepapers/latest/aws-overview/compute-services.html
- Choosing an AWS networking and content delivery service: https://docs.aws.amazon.com/decision-guides/latest/decision-guides/choosing-networking-and-content-delivery-service.html
- Conectividade altamente disponível (Well-Architected): https://docs.aws.amazon.com/wellarchitected/latest/framework/rel02-bp01.html
- Deploy programático, CI/CD e IaC (Well-Architected): https://docs.aws.amazon.com/wellarchitected/latest/framework/sec11-bp07.html
- SQS, SNS ou EventBridge (Decision Guides): https://docs.aws.amazon.com/decision-guides/latest/decision-guides/sns-or-sqs-or-eventbridge.html?icmpid=docs_homepage_decision_guides
- Secrets Manager e Parameter Store: https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/AWSHowTo.secrets.Secrets-Manager-and-Parameter-Store.html
- Management and governance (visão geral AWS): https://docs.aws.amazon.com/whitepapers/latest/aws-overview/management-governance.html
- AWS Organizations: https://docs.aws.amazon.com/organizations/latest/userguide/orgs_introduction.html
- Cloud Financial Management on AWS: https://docs.aws.amazon.com/solutions/cloud-financial-management-on-aws/
- Serviços no escopo Cloud Practitioner (catálogo de referência): https://docs.aws.amazon.com/aws-certification/latest/cloud-practitioner-02/clf-02-in-scope-services.html

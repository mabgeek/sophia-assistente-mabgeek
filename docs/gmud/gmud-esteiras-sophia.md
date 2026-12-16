# GMUD — Esteiras de implantação da Sophia (dev, teste, homologação e produção blue/green)

- **Projeto:** Sophia Bot (MAB GEEK)
- **Repositório:** `mabgeek/sophia-assistente-mabgeek`
- **Solicitante:** Dohko
- **Responsável pela infraestrutura:** Paulo
- **Status:** aguardando aprovação — **sem GMUD aprovado, não se ativa deploy real em produção**
- **Data de elaboração:** 2026-12-16
- **Janela de implantação:** a definir e registrar aqui antes da execução (data, hora de início/fim em America/Sao_Paulo e duração estimada), com aprovação prévia registrada na seção 8.

## 1. Descrição e justificativa da mudança

Implantar as esteiras (pipelines) de desenvolvimento, teste, homologação e produção da Sophia, com produção em modelo **blue/green** (duas cores, apenas uma recebendo tráfego por vez), acompanhadas de documentação e wiki.

Justificativa:

- Padronizar o caminho do código até produção, com promoção controlada entre ambientes em vez de deploy manual ad hoc.
- Permitir validar cada versão em teste/homologação antes de produção e reduzir risco na virada com blue/green: a nova versão sobe na cor inativa, é validada sem tráfego real e só então recebe o tráfego; em caso de problema, o retorno é a volta do tráfego para a cor anterior.
- Dar rastreabilidade: cada implantação ligada a commit/PR, aprovações, validações e registro pós-implantação, referenciável na documentação/wiki e no card do Trello.

Escopo desta GMUD:

- Definição e ativação das esteiras por ambiente e do processo de promoção entre eles.
- Mecanismo blue/green em produção, incluindo troca e retorno de tráfego entre cores.
- Validações/healthchecks, critérios de sucesso, rollback e comunicação descritos abaixo.

Fora do escopo (dependências/pendências registradas à parte):

- Definições ainda pendentes da ativação AWS (usuário IAM com MFA, região/tamanho da EC2, domínio/DNS `dash.sophia.com.br` e quem registra/paga, Budgets/alerta de custo, segredos no servidor/Parameter Store). Sem essas definições, não há ambiente de produção para ativar.
- Contratação/pagamento de qualquer serviço, concessão de admin a terceiros e compartilhamento de credenciais — nenhum desses itens é autorizado por esta GMUD.

## 2. Ambientes afetados

| Ambiente | Finalidade | Observações |
|---|---|---|
| Desenvolvimento | Integração contínua do trabalho em andamento | Deploy automático a partir da branch de desenvolvimento, sem dados reais de clientes |
| Teste | Validação funcional e de regressão | Ambiente de teste já usado pelo time para validação das telas/jornadas |
| Homologação | Validação final pré-produção, o mais próximo possível de produção | Promoção somente após validações em teste; base para aprovação da ida a produção |
| Produção — blue | Uma das duas cores de produção | Recebe tráfego apenas quando é a cor ativa |
| Produção — green | A outra cor de produção | Recebe a nova versão para validação antes da virada; vira ativa após aprovação e healthchecks |

Premissas de infraestrutura já decididas pelo time:

- Nuvem AWS na conta da MAB GEEK; bootstrap inicial pelo console com IAM/MFA (EC2, Elastic IP, Security Group, role OIDC, Budgets).
- Deploy por GitHub Actions com OIDC + SSM, sem chave longa; console AWS só para o bootstrap.
- Caddy como proxy HTTPS no mesmo domínio do painel (sessão/cookie e CSRF validados atrás do proxy).
- Segredos fora do repositório e do Slack (servidor/Parameter Store).

## 3. Riscos, impacto e janela de implantação

| Risco | Impacto | Mitigação |
|---|---|---|
| Nova versão com defeito em produção | Indisponibilidade ou comportamento incorreto para os servidores/clientes | Blue/green: validar na cor inativa antes da virada; rollback = retorno do tráfego à cor anterior |
| Escrita do painel atrás do proxy (403 conhecido) | Painel somente leitura/demo; salvar não persiste | Manter somente leitura até corrigir e validar salvar atrás do Caddy no mesmo domínio (sessão Discord + `guild_id` + CSRF); 401/403 tratados como somente leitura |
| Sessão/cookie/CSRF divergentes entre ambientes | Login/logout e salvamento quebrados só em produção | Validar jornada completa (entrar, autorizar, escolher servidor, salvar, sair) em homologação e na cor inativa antes da virada |
| Migração/contrato de dados incompatível entre cores | Cor nova e cor anterior lendo/escrevendo formatos divergentes | Mudanças de contrato compatíveis com a versão anterior durante a janela; sem migração destrutiva na mesma implantação |
| Custo AWS acima do esperado | Cobrança não planejada | Budgets/alerta de custo configurados no bootstrap; cores blue/green dimensionadas antes da ativação |
| Segredo exposto em pipeline/log | Acesso indevido | OIDC sem chave longa, segredos no servidor/Parameter Store, nunca no Slack/repositório; mascaramento em logs |
| Janela mal comunicada | Time/clientes pegos de surpresa | Comunicação prévia (seção 8) e registro de início/fim da janela |

- **Impacto esperado para o usuário final:** nenhum durante a preparação e validação na cor inativa; na virada de tráfego, no máximo uma breve reconexão. Qualquer impacto maior que isso é critério de rollback.
- **Janela de implantação:** a definir com Sr. Cléo, Nones e TL e registrar aqui antes da execução. Sem janela e aprovações registradas, a implantação em produção não começa.

## 4. Plano de execução passo a passo e responsáveis

1. **Pré-requisitos** — Paulo: confirmar definições AWS pendentes (IAM/MFA, região/EC2, domínio/DNS, Budgets, segredos) e que o pacote de infraestrutura está aplicado; Dohko: esteiras de dev/teste/homologação/produção prontas e documentadas na wiki.
2. **Congelar a versão candidata** — Dohko/Rebeca: identificar commit/PR exato que será promovido; CI verde (testes, Build Docker, SonarQube).
3. **Promover dev → teste** — esteira automática; Rebeca/Dohko validam jornadas e regressões em teste.
4. **Promover teste → homologação** — após validação em teste; validar jornada completa atrás do proxy (login Discord, escolha de servidor, painel, salvar com sessão + CSRF, sair e refazer a jornada).
5. **Aprovações** — Sr. Cléo, Nones e TL aprovam a ida a produção (seção 8), com janela registrada.
6. **Subir a nova versão na cor inativa de produção** (blue ou green, a que não estiver recebendo tráfego) — Paulo/Dohko via esteira (GitHub Actions OIDC + SSM), sem tráfego real.
7. **Healthchecks na cor inativa** (seção 5) — Paulo/Dohko; qualquer falha bloqueia a virada.
8. **Virada de tráfego** para a nova cor — Paulo, dentro da janela aprovada; registrar horário.
9. **Validação pós-virada** (seção 5) e monitoramento inicial — Paulo/Dohko/Rebeca.
10. **Comunicação de conclusão** ao time (seção 8) e abertura do período de observação; a cor anterior permanece intacta e pronta para rollback durante esse período.
11. **Revisão pós-implantação** (seção 9) e encerramento da GMUD com os registros.

## 5. Validações, healthchecks e critérios de sucesso

Antes da virada (cor inativa) e repetidos após a virada:

- [ ] CI da versão candidata verde: testes, Build Docker e SonarQube.
- [ ] Aplicação sobe na cor alvo e responde ao healthcheck HTTP do painel/API sem erro.
- [ ] Bot conectado e respondendo no Discord (sem erro de token/intents nos logs).
- [ ] Jornada completa: Painel de controle → autenticação Discord (deslogado autentica antes) → escolha de servidores → janela do cliente.
- [ ] Salvar atrás do Caddy no mesmo domínio persiste e recarrega (sessão + `guild_id` + CSRF); sem 403 indevido.
- [ ] Sair revoga a sessão e exige refazer a jornada; sessões/dispositivos listam e revogam conforme contrato.
- [ ] Logs sem erro novo relevante e sem segredo exposto; métricas/alertas (CloudWatch) normais.
- [ ] Custo/Budgets sem alerta disparado pela implantação.

**Critérios de sucesso:** todos os itens acima aprovados na cor nova, tráfego estável na nova cor durante o período de observação definido na janela, e nenhuma regressão reportada pelo time. Sem isso, a implantação não é considerada concluída e avalia-se o rollback.

## 6. Plano de rollback

Gatilhos: healthcheck falhando, jornada quebrada (login/salvar/sair), erro relevante em log, impacto ao usuário acima do previsto ou decisão de Sr. Cléo/Nones/TL.

Procedimento:

1. **Voltar o tráfego para a cor anterior** (blue/green): a cor anterior, mantida intacta durante o período de observação, volta a ser a ativa. Esse é o rollback primário e deve ser executável sem novo deploy.
2. Confirmar healthchecks e jornada completa na cor restaurada (seção 5).
3. Comunicar o rollback ao time imediatamente (seção 8), com horário e motivo.
4. Preservar logs/evidências da cor com problema para análise; não apagar a cor defeituosa antes da revisão pós-implantação.
5. Se o problema envolver dados/contrato, interromper escritas que agravem a divergência e escalar para Dohko (back-end) e Paulo (infra) antes de qualquer correção manual; nenhuma exclusão ou mudança irreversível sem aprovação registrada.
6. Nova tentativa só com causa identificada, correção validada em teste/homologação e nova aprovação registrada nesta GMUD (ou em GMUD complementar).

## 7. Comunicação ao time

- Antes: anunciar no canal `#sophia-assistente-mabgeek` a janela, a versão candidata (commit/PR) e o link desta GMUD; ligar a GMUD na documentação/wiki e no card do Trello correspondente.
- Durante: registrar início da virada, resultado dos healthchecks e qualquer desvio.
- Depois: anunciar conclusão ou rollback, cor ativa final e link da revisão pós-implantação.
- Nunca comunicar segredos, senhas ou tokens em nenhum canal.

## 8. Aprovações necessárias

| Aprovador | Papel | Decisão | Data/hora |
|---|---|---|---|
| Sr. Cléo Nascimento | Aprovação da mudança e da janela | pendente | — |
| Nones | Aprovação da mudança e da janela | pendente | — |
| TL | Aprovação técnica (esteiras/blue-green) | pendente | — |
| Michel Piroutek | Arquiteto de negócios — aprovação para ir a produção (PRD) | pendente | — |
| Sr. Cléo Nascimento | Arquiteto de soluções — aprovação para ir a produção (PRD) | pendente | — |

Regra: **sem as aprovações acima e a janela registradas, não se ativa deploy real em produção.** **Gate de produção (decisão do Sr. Cléo, 2026-12-16): ir para produção (PRD) exige aprovação de Michel Piroutek (arquiteto de negócios) e do Sr. Cléo (arquiteto de soluções), além do GMUD aprovado.** Sem essas aprovações registradas, não se ativa produção, não se liga o gate de deploy e não se troca tráfego blue/green. Aprovações podem ser registradas no Slack/Trello, desde que referenciadas aqui com link e horário.

## 9. Revisão pós-implantação

A preencher após a implantação (ou após rollback):

- Versão implantada (commit/PR) e cor que ficou ativa:
- Janela executada (início/fim reais) e desvios do plano:
- Resultado dos healthchecks e do período de observação:
- Incidentes, impacto percebido e necessidade de rollback:
- Custos observados vs. esperado:
- Lições aprendidas e ações de melhoria (com responsáveis):
- Links: esteira/execução, wiki, card do Trello, comunicações no Slack:

## 10. Referências

- Documentação/wiki das esteiras (Dohko) — ligar aqui quando publicada.
- Card do Trello da implantação — ligar aqui quando criado/identificado.
- Pacote de infraestrutura EC2/Caddy e checklist de go-live do time.
- Decisão de deploy: GitHub Actions com OIDC + SSM, sem chave longa; console AWS/IAM/MFA só para o bootstrap inicial.

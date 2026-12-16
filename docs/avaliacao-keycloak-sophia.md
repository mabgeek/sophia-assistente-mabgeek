# Avaliação Keycloak — Sophia Bot (MAB GEEK)

> Avaliação do Keycloak para gestão de tokens/identidade da Sophia, comparando com Amazon Cognito e com manter o modelo atual. Contexto conhecido: bot Discord + painel web (Python/TypeScript), SSO com Discord, subindo para EC2 na AWS, matriz de responsabilidade em desenho (ver `matriz-responsabilidade-sophia.md`). Itens não confirmados estão marcados como **a confirmar**. Preços citados são referência pública e devem ser validados na calculadora AWS/região escolhida antes de qualquer decisão de custo.

---

## 1. Resumo executivo

- **Keycloak** é um servidor de identidade open source (OIDC/OAuth2/SAML) que a equipe **hospeda e opera**: realms, usuários, grupos, roles, clients, tokens e até autorização fina (resources/scopes/policies) ficam sob controle total — em troca de operar banco, backup, upgrade, HA e segurança do próprio Keycloak.
- **Amazon Cognito** é o equivalente **gerenciado** na AWS: user pools (diretório/login/MFA/federação) e identity pools (credenciais AWS temporárias), cobrados por usuário ativo mensal (MAU), sem servidor para operar.
- **Manter o atual** (SSO Discord + matriz própria) é o caminho de menor atrito hoje, desde que tokens sejam tratados com hash, escopo, expiração e revogação, como na matriz proposta.

**Recomendação por estágio:** agora, manter o atual e construir a matriz bem feita; se surgir necessidade de login próprio (e-mail/senha, MFA, federação de empresas clientes), preferir **Cognito** pelo custo operacional zero na AWS; adotar **Keycloak** apenas se houver requisito forte de controle/portabilidade/autorização fina centralizada **e** capacidade de operá-lo como produto crítico — idealmente fora da mesma EC2 da aplicação, com PostgreSQL gerenciado.

## 2. O que cada opção resolve (e o que não resolve)

| Necessidade | Atual (Discord SSO + matriz) | Cognito | Keycloak |
|---|---|---|---|
| Login do painel | Via Discord | Próprio, social, SAML/OIDC | Próprio, social, SAML/OIDC, federação |
| MFA/passkey | Depende do Discord | Sim (recursos variam por plano) | Sim |
| Tokens de acesso (JWT) | Emissão própria | Sim, com claims/grupos; customização avançada via Lambda trigger nos planos Essentials/Plus | Sim, com mappers/roles/grupos |
| Autorização fina menu×funcionalidade×empresa | **Matriz própria** | Matriz própria (grupos/claims ajudam, não substituem) | Authorization Services (resources/scopes/policies) ou matriz própria |
| Tokens de integração × ordem de serviço | Matriz própria | Client credentials (M2M), sem vínculo nativo com OS | Service accounts/client credentials, sem vínculo nativo com OS |
| Operação | Só a aplicação | AWS opera | **Equipe opera tudo** |
| Portabilidade | Alta | Baixa (serviço AWS) | Alta (open source, padrão OIDC) |

Ponto central: **nem Keycloak nem Cognito substituem a matriz** usuário×empresa×menu×funcionalidade×ordem_serviço. Eles cuidam de autenticação e emissão de token; a autorização de negócio continua sendo desenho da Sophia. Trocar o provedor sem matriz só muda onde o problema mora.

## 3. Keycloak em detalhe

### 3.1 Capacidades relevantes

- **Realms** isolam usuários/roles/clients; **clients** representam aplicações; **roles** (realm/client, compostas) e **grupos** organizam permissões; **protocol mappers** colocam atributos/roles nos tokens.
- **Authorization Services**: autorização fina com resources, scopes, permissions e policies (RBAC/ABAC/contexto/tempo), com decisão centralizada — poderia modelar menu/funcionalidade como resource/scope, mas empresa/categoria/vigência/quem concedeu continuariam precisando de modelagem própria ou atributos.
- Tokens OIDC padrão (ID/access/refresh), service accounts para máquina-a-máquina, federação de identidade e de usuários.

### 3.2 Operação na AWS (o custo escondido)

Keycloak em produção **não é** "subir um container na EC2 da Sophia":

- **Banco relacional obrigatório** (PostgreSQL é o caminho principal; o banco `dev-file` embutido é só para desenvolvimento). Na AWS: RDS/Aurora PostgreSQL com backup automático, ou PostgreSQL operado pela equipe.
- **Backup/restore**: backup do banco (contém usuários, hashes de senha, clients/secrets e chaves de assinatura) + configuração/temas/providers; export de realm tem limitações como backup e exige consistência. Backup sem teste de restauração não conta.
- **HA**: mais de um nó atrás de balanceador, cache distribuído (Infinispan), banco com failover; multi-site é arquitetura avançada com replicação síncrona. Um nó só = ponto único de falha do login inteiro.
- **Upgrades e patches**: Keycloak lança versões com frequência; upgrade exige teste, janela e rollback planejado. Vulnerabilidade no IdP é vulnerabilidade em tudo.
- **Segurança**: HTTPS, console admin restrito (nunca público sem proteção), MFA de admins, rotação de chaves, logs/eventos, proteção contra força bruta, segredos fora do Git.
- **Custo AWS**: instâncias/containers do Keycloak + ALB + RDS/Aurora + backups/logs. Mesmo enxuto, é uma **segunda aplicação crítica** para operar, além da Sophia. Sem preço fechado aqui: depende de região, tamanho e HA — validar na calculadora.

### 3.3 Riscos

- Equipe pequena operando IdP próprio: risco de indisponibilidade do login e de configuração insegura maior que o benefício no estágio atual.
- Acoplamento: se a matriz for modelada só dentro do Keycloak, sair dele depois custa caro. Mitigação: matriz própria como fonte de verdade e Keycloak só autenticando/emitindo token.

## 4. Amazon Cognito em detalhe

- **User pools**: diretório, login, MFA, federação social/SAML/OIDC, grupos e claims no token; customização de access token via Lambda trigger nos planos Essentials/Plus.
- **Identity pools**: credenciais AWS temporárias para usuários — só se o painel precisar acessar recursos AWS direto, o que **não** é o caso conhecido da Sophia.
- **Custo por MAU**: planos Lite/Essentials/Plus; referência pública (validar região): Lite e Essentials com faixa gratuita de 10.000 MAU/mês por conta/organização, depois valor por MAU (Essentials na casa de US$ 0,015/MAU), Plus sem faixa gratuita e com recursos de proteção contra ameaças; federação SAML/OIDC e tokens M2M têm cobrança própria. Para a escala inicial da Sophia, a tendência é custo próximo de zero — **confirmar** com MAU estimado e região.
- **Operação**: AWS cuida de HA, patch e escala; equipe configura pool, clients, domínios, e-mails/SMS e políticas.
- **Limites**: menos flexível que Keycloak em fluxos customizados, temas e autorização fina; lock-in AWS; exportação/migração de usuários exige planejamento (senhas não são exportáveis em claro).

## 5. Manter o modelo atual

- **Prós:** zero nova infraestrutura, SSO Discord já é a identidade natural da comunidade, matriz própria resolve a autorização fina e o token×OS.
- **Contras:** depende do Discord para login do painel; sem login próprio para empresas/clientes que não usam Discord; emissão/revogação de token é responsabilidade da aplicação (exige disciplina: hash, escopo, expiração, rotação, auditoria).
- **Quando deixa de atender:** cliente/empresa externa sem Discord, exigência contratual de MFA/SSO corporativo, múltiplas aplicações precisando do mesmo login, auditoria de identidade mais rigorosa.

## 6. Comparação direta

| Critério | Atual | Cognito | Keycloak |
|---|---|---|---|
| Tempo para implantar | Já existe | Baixo/médio | Médio/alto |
| Custo operacional mensal | Mínimo | Baixo (por MAU) | Infra + horas de operação |
| HA/backup | Da aplicação | Gerenciado | Equipe projeta e testa |
| Autorização fina | Matriz própria | Matriz própria | Nativa + matriz/atributos |
| Login corporativo (SAML/OIDC) | Não | Sim | Sim |
| Controle/portabilidade | Alto | Baixo | Alto |
| Risco principal | Dependência do Discord | Lock-in/limites do serviço | Operar IdP crítico com equipe enxuta |

## 7. Recomendação por estágio

1. **Agora (EC2 inicial):** manter SSO atual + implementar a matriz e a gestão de tokens×OS com hash/escopo/expiração/revogação. Não adicionar Keycloak na mesma EC2.
2. **Se precisar de login próprio/federação:** avaliar **Cognito Essentials** primeiro (custo por MAU, operação zero), mantendo a matriz como fonte de autorização e guardando só o ID externo do usuário.
3. **Keycloak só com gatilho claro:** requisito de portabilidade/multi-nuvem, autorização fina centralizada para várias aplicações, ou federação complexa que o Cognito não atenda — e com desenho próprio: nós dedicados (ECS/EC2), RDS/Aurora PostgreSQL, ALB/HTTPS, backup com restauração testada, upgrade programado e dono operacional nomeado.
4. **Prova de conceito antes de decidir:** se a equipe quiser validar Keycloak, POC isolada fora de produção, com realm de teste, medindo esforço de operação (upgrade, backup/restore, failover) — não só "login funcionou".

## 8. Migração (qualquer caminho)

- Separar **autenticação** de **autorização**: aplicação confia no token para identidade (`sub`/ID externo) e consulta a matriz para permissão.
- Mapear usuários atuais para `id_usuario` interno estável; nunca usar e-mail como chave.
- Senhas não migram em claro entre provedores: planejar redefinição ou federação durante a transição.
- Tokens de integração: reemitir com novo escopo/vigência e revogar os antigos; vínculo com `ordem_servico` permanece na matriz.
- Rollback: manter provedor anterior aceito durante a janela de migração, com critério de corte definido.

## 9. Perguntas pendentes

1. Quem fará login no painel: só equipe/comunidade Discord ou também empresas/clientes externos?
2. Há exigência de MFA, login corporativo (SAML/OIDC) ou auditoria formal de identidade?
3. Quantos usuários ativos/mês (MAU) estimados? Qual região AWS e orçamento?
4. Tokens são de usuário, integração ou serviço? Volume e validade esperados?
5. Se Keycloak: quem é o dono operacional (upgrade, backup, plantão) e qual SLA de login?
6. A matriz ficará na aplicação ou querem autorização centralizada no provedor?

## 10. Fontes oficiais

- Keycloak — Server Administration Guide: https://www.keycloak.org/docs/26.5.7/server_admin/index.html
- Keycloak — Authorization Services Guide: https://www.keycloak.org/docs/26.5.7/authorization_services/
- Keycloak — Configuring the database: https://www.keycloak.org/26.7/server/db
- Keycloak — High availability (multi-cluster): https://www.keycloak.org/high-availability/multi-cluster/concepts
- Amazon Cognito — Pricing: https://aws.amazon.com/cognito/pricing
- Amazon Cognito — User pool feature plans: https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-sign-in-feature-plans.html
- Amazon Cognito — Pre token generation Lambda trigger: https://docs.aws.amazon.com/cognito/latest/developerguide/user-pool-lambda-pre-token-generation.html
- Amazon Cognito — Access token: https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-the-access-token.html?ref=maxrohde.com

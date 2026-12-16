# Matriz de responsabilidade — Sophia Bot (MAB GEEK)

> Modelo inicial proposto a partir da demanda do Sr. Cléo: matriz **usuário × perfil × permissão × empresa × categoria × menu × funcionalidade/subfuncionalidade**, com status ativo/inativo por `id_usuario`/`id_empresa` e gestão de tokens vinculados a `ordem_servico`.
> Status: **proposta para validação da equipe**. Menus, funcionalidades e perfis reais ainda **não foram informados** — os exemplos abaixo são fictícios e estão marcados. Nada aqui deve ser tratado como catálogo real do produto.

---

## 1. Objetivo

Responder, de forma auditável, a quatro perguntas:

1. **Quem** (usuário) pode fazer **o quê** (permissão sobre menu/funcionalidade/subfuncionalidade)?
2. **Onde** esse acesso vale (empresa, categoria)?
3. **Por quanto tempo** (vigência) e **quem concedeu**?
4. **Qual token** está associado a qual ordem de serviço, sem nunca guardar o token em claro?

A matriz é a **fonte de verdade de autorização da aplicação**. Autenticação (quem é o usuário) pode vir de Discord SSO, Keycloak ou Cognito — ver `avaliacao-keycloak-sophia.md` — mas a decisão fina "pode acessar este menu nesta empresa?" deve ser consultável nesta matriz, independentemente do provedor de login.

## 2. Conceitos

| Conceito | Significado | Observação |
|---|---|---|
| Usuário | Pessoa identificada por `id_usuario` estável | Não usar e-mail/nome como chave |
| Perfil | Conjunto reutilizável de permissões (papel) | Ex.: perfil genérico, a definir pela equipe |
| Permissão | Ação permitida: `visualizar`, `criar`, `editar`, `excluir`, `aprovar`, `exportar`, `administrar` | Lista fechada, a validar |
| Empresa | Tenant/organização (`id_empresa`) onde o acesso vale | Usuário pode ter acessos diferentes por empresa |
| Categoria | Agrupamento de negócio da empresa ou do acesso | Semântica **a confirmar** com Sr. Cléo |
| Menu | Item de navegação do painel | Catálogo real pendente |
| Funcionalidade | Capacidade dentro de um menu | Catálogo real pendente |
| Subfuncionalidade | Ação/tela específica dentro da funcionalidade | Catálogo real pendente |
| Token | Credencial emitida para integração/serviço, vinculada a uma ordem de serviço | Guardar só hash/metadados, nunca o valor |
| Ordem de serviço | Registro que justifica a emissão/uso do token (`ordem_servico`) | Chave de rastreabilidade |

## 3. Modelo de dados inicial

### 3.1 `usuario`

| Campo | Tipo | Regra |
|---|---|---|
| `id_usuario` | UUID/ID interno | PK, imutável |
| `identidade_externa` | texto | ID no provedor de login (Discord/Keycloak/Cognito), único |
| `nome_exibicao` | texto | Apenas exibição |
| `status` | `ativo`/`inativo` | Inativo bloqueia tudo, mesmo com concessões ativas |
| `criado_em`, `atualizado_em` | timestamp | Auditoria |

### 3.2 `empresa`

| Campo | Tipo | Regra |
|---|---|---|
| `id_empresa` | UUID/ID interno | PK |
| `nome` | texto | Exibição |
| `categoria` | texto/FK | Categoria da empresa — valores a definir |
| `status` | `ativo`/`inativo` | Empresa inativa bloqueia acessos dela |

### 3.3 `usuario_empresa` — vínculo e status por par

É aqui que mora o **ativo/inativo por `id_usuario` × `id_empresa`** pedido pelo Sr. Cléo: o mesmo usuário pode estar ativo numa empresa e inativo em outra.

| Campo | Tipo | Regra |
|---|---|---|
| `id_usuario`, `id_empresa` | FK | PK composta, único |
| `status` | `ativo`/`inativo` | Inativo = sem acesso àquela empresa |
| `vigencia_inicio`, `vigencia_fim` | data/timestamp | `vigencia_fim` nulo = sem prazo |
| `concedido_por` | `id_usuario` | Quem concedeu |
| `motivo` | texto | Justificativa (ex.: ordem de serviço, chamado) |
| `ultima_revisao_em`, `ultima_revisao_por` | timestamp/FK | Revisão periódica de acessos |

### 3.4 `perfil` e `perfil_permissao`

| Tabela | Campos principais |
|---|---|
| `perfil` | `id_perfil`, `nome`, `descricao`, `status` |
| `perfil_permissao` | `id_perfil`, `menu`, `funcionalidade`, `subfuncionalidade` (nula = todas), `permissao` |

### 3.5 `catalogo_acesso` — menus/funcionalidades

Catálogo versionado do que pode ser concedido. Sem catálogo, a matriz vira texto livre e impossível de auditar.

| Campo | Regra |
|---|---|
| `menu`, `funcionalidade`, `subfuncionalidade` | Códigos estáveis (slug), não o rótulo da tela |
| `descricao` | O que é |
| `status` | `ativo`/`descontinuado` |
| `versao_catalogo` | Permite saber o que existia em cada época |

### 3.6 `concessao` — a linha da matriz

Uma linha = uma concessão efetiva. É a tabela que a aplicação consulta.

| Campo | Regra |
|---|---|
| `id_concessao` | PK |
| `id_usuario`, `id_empresa` | Obrigatórios; acesso é sempre dentro de uma empresa |
| `id_perfil` | Perfil de origem (nulo se concessão direta excepcional) |
| `categoria` | Categoria aplicável ao acesso — semântica a confirmar |
| `menu`, `funcionalidade`, `subfuncionalidade` | Do catálogo; subfuncionalidade nula = todas da funcionalidade |
| `permissao` | Da lista fechada |
| `efeito` | `permitir`/`negar` — negação explícita vence permissão |
| `status` | `ativo`/`inativo`/`revogado` |
| `vigencia_inicio`, `vigencia_fim` | Fora da vigência = sem efeito |
| `concedido_por`, `concedido_em`, `motivo` | Quem, quando, por quê |
| `revogado_por`, `revogado_em`, `motivo_revogacao` | Preenchidos na revogação; nunca apagar a linha |
| `ultima_revisao_em`, `ultima_revisao_por`, `proxima_revisao_em` | Revisão periódica |

> Alternativa mais simples para começar: conceder **perfil ao usuário na empresa** (`usuario_empresa_perfil`) e expandir as permissões do perfil na leitura. A tabela `concessao` materializada facilita auditoria e exceções (`negar`, vigência própria). Recomendação: começar por perfil+exceções e materializar a visão da matriz para consulta/relatório.

### 3.7 `token` × `ordem_servico`

| Campo | Regra |
|---|---|
| `id_token` | PK, identificador público do token (prefixo visível) |
| `ordem_servico` | FK/código da OS que justifica o token — obrigatório |
| `id_empresa`, `id_usuario_responsavel` | Dono e responsável |
| `escopos` | Lista de permissões do token (menor privilégio) |
| `token_hash` | **Somente hash** (ex.: SHA-256 de token aleatório longo, ou Argon2/bcrypt se for segredo curto) |
| `status` | `ativo`/`revogado`/`expirado` |
| `emitido_em`, `emitido_por`, `expira_em` | Vigência curta e renovável |
| `ultimo_uso_em`, `ultimo_ip` | Detecção de uso anômalo |
| `revogado_em`, `revogado_por`, `motivo_revogacao` | Revogação imediata sem apagar histórico |

**Regras de token:** valor em claro exibido **uma única vez** na emissão; nunca em log, Slack, card ou banco; comparação em tempo constante; rotação com período de sobreposição curto; token vazado = revogar e reemitir, nunca "trocar a senha do token".

## 4. Regras de decisão (ordem de avaliação)

Acesso permitido somente se **todas** forem verdadeiras:

1. `usuario.status = ativo`
2. `empresa.status = ativo`
3. `usuario_empresa.status = ativo` e dentro da vigência
4. Existe concessão `permitir` ativa e vigente para menu/funcionalidade/subfuncionalidade/permissão
5. **Não** existe concessão `negar` ativa para o mesmo escopo (negação vence)
6. Se for token: token ativo, não expirado, escopo cobre a ação e `ordem_servico` válida

Padrões seguros: **negar por padrão** (sem concessão = sem acesso); menu visível no painel só se houver ao menos uma funcionalidade permitida nele — mas **esconder menu não é segurança**: a API/back-end deve verificar a matriz em toda operação.

## 5. Governança

- **Quem concede:** apenas perfis administradores definidos pela equipe; quem concede não aprova o próprio acesso (segregação).
- **Vigência:** acesso temporário com `vigencia_fim`; acesso permanente revisado periodicamente (`proxima_revisao_em`, sugestão trimestral para acessos sensíveis).
- **Última revisão:** registrar quem revisou e quando; revisão vencida gera alerta/card, não revogação automática silenciosa.
- **Auditoria:** toda concessão/revogação/uso de token gera registro imutável (quem, quando, o quê, motivo). Nunca `DELETE` em concessão/token — revogar.
- **Desligamento:** inativar `usuario` ou `usuario_empresa` corta o acesso de imediato, sem precisar caçar concessões.
- **Relatório da matriz:** visão exportável usuário × empresa × perfil × menu × funcionalidade × permissão × status × vigência × concedido por × última revisão.

## 6. Exemplos fictícios

> ⚠️ **Exemplos 100% fictícios**, apenas para ilustrar o formato. Menus, perfis e empresas abaixo **não são reais**.

| Usuário (fictício) | Empresa (fictícia) | Perfil (fictício) | Categoria | Menu (fictício) | Funcionalidade (fictícia) | Subfunc. | Permissão | Status | Vigência | Concedido por | Última revisão |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ana.exemplo | Empresa Alfa | operador | — | `menu-exemplo-a` | `func-exemplo-1` | — | visualizar | ativo | 2026-01-01 → — | admin.exemplo | 2026-01-01 |
| ana.exemplo | Empresa Alfa | operador | — | `menu-exemplo-a` | `func-exemplo-1` | `sub-exemplo-x` | editar | ativo | 2026-01-01 → 2026-03-31 | admin.exemplo | 2026-01-01 |
| bruno.exemplo | Empresa Beta | consulta | — | `menu-exemplo-b` | `func-exemplo-2` | — | exportar | **negar** | ativo | — | admin.exemplo | 2026-01-01 |
| carla.exemplo | Empresa Alfa | — | — | — | — | — | — | **usuário inativo na empresa** | — | admin.exemplo | 2026-01-01 |

Token fictício: `id_token=tok_exemplo_001`, `ordem_servico=OS-EXEMPLO-001`, escopo `visualizar`, expira em 30 dias, valor em claro **não registrado** — só `token_hash`.

## 7. Perguntas pendentes para a equipe

1. Quais são os **menus, funcionalidades e subfuncionalidades reais** do painel? (catálogo para `catalogo_acesso`)
2. Quais **perfis** existem/querem existir e o que cada um pode fazer?
3. O que é **categoria** neste contexto: categoria da empresa, do usuário, do acesso ou do menu?
4. A lista de **permissões** (`visualizar/criar/editar/excluir/aprovar/exportar/administrar`) atende ou há ações próprias?
5. Usuário pode pertencer a **várias empresas**? Quem administra cada empresa?
6. Tokens são para **integração externa, bot ou usuário**? Qual formato de `ordem_servico` e quem emite/revoga?
7. Qual a **validade padrão** de concessão e de token? Quem faz a revisão periódica?
8. A matriz vale também para comandos do **bot no Discord** ou só para o painel?
9. Existe base atual de usuários/permissões para migrar? Em que formato?
10. Precisa de **aprovação** (dupla) para concessões sensíveis, como `administrar` e `excluir`?

## 8. Próximos passos sugeridos

1. Equipe valida conceitos e responde às perguntas da seção 7, começando pelo catálogo de menus/funcionalidades.
2. Implementar tabelas `usuario`, `empresa`, `usuario_empresa`, `perfil`, `catalogo_acesso`, `concessao`, `token` com auditoria.
3. Back-end consulta a matriz em toda operação; painel usa a mesma fonte para montar menus.
4. Relatório/exportação da matriz e rotina de revisão de acessos.
5. Decidir provedor de autenticação (ver avaliação Keycloak) sem acoplar a matriz a ele: guardar só `identidade_externa`.

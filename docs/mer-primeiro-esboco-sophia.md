# Sophia — primeiro esboço do modelo entidade-relacionamento (MER)
*Esboço em 17/12/2026 a pedido de Michel, a partir do mapa mental das entidades de negócio (quadro MER-SOPHIA-BOT no Miro). Não é o MER aprovado — decisão Michel + Cléo. Regra de ouro: dados isolados por `guild_id`. PK = chave primária; FK = chave estrangeira.*

## Entidades centrais
### COMUNIDADE (guild)
- `guild_id` PK — id do servidor no Discord
- nome, dono_id FK→USUARIO, plano_id FK→PLANO, criado_em

### USUARIO
- `usuario_id` PK; `discord_id` único; nome_exibicao; criado_em

### MEMBRO (usuário × comunidade)
- PK (`guild_id` FK, `usuario_id` FK); apelido; entrou_em; saiu_em; xp_texto; xp_voz; nivel

### CONFIGURACAO_SERVIDOR
- `guild_id` PK/FK; prefixo; canal_boas_vindas_id; canal_despedida_id; autorole_id; toggles (JSON)

### CANAL / CARGO
- CANAL: `canal_id` PK; `guild_id` FK; nome; tipo
- CARGO: `cargo_id` PK; `guild_id` FK; nome

### PAINEL_CARGO / BOTAO_CARGO
- PAINEL_CARGO: `painel_id` PK; `guild_id` FK; canal_id FK; mensagem_id
- BOTAO_CARGO: `botao_id` PK; painel_id FK; cargo_id FK; rotulo; emoji

## Acesso (RBAC + matriz)
### MEMBRO_TIME / SESSAO
- MEMBRO_TIME: `id` PK; usuario_id FK; ativo
- SESSAO: `sessao_id` PK; usuario_id FK; dispositivo; criada_em; expira_em; revogada_em

### PERFIL / PERMISSAO / FUNCIONALIDADE
- PERFIL: `perfil_id` PK; nome (admin/operator/auditor/viewer)
- PERMISSAO: `permissao_id` PK; codigo
- FUNCIONALIDADE: `funcionalidade_id` PK; menu; nome
- PERFIL_PERMISSAO: PK (perfil_id FK, permissao_id FK)
- PERMISSAO_FUNCIONALIDADE: PK (permissao_id FK, funcionalidade_id FK)
- USUARIO_PERFIL: PK (usuario_id FK, perfil_id FK)

### EMPRESA / CONCESSAO / TOKEN / ORDEM_SERVICO
- EMPRESA: `empresa_id` PK; nome
- USUARIO_EMPRESA: PK (usuario_id FK, empresa_id FK); vigencia_inicio; vigencia_fim
- CATALOGO_ACESSO: `item_id` PK; funcionalidade_id FK; categoria
- CONCESSAO: `concessao_id` PK; usuario_id FK; item_id FK; concedido_por FK→USUARIO; vigencia; revisao_em
- ORDEM_SERVICO: `os_id` PK; descricao; solicitante_id FK; estado
- TOKEN: `token_id` PK; usuario_id FK; os_id FK; hash; expira_em; revogado_em

## Comunicação
### EMBED_TEMPLATE / MENSAGEM_AGENDADA / WEBHOOK
- EMBED_TEMPLATE: `template_id` PK; guild_id FK; nome; conteudo (JSON)
- MENSAGEM_AGENDADA: `agendamento_id` PK; guild_id FK; template_id FK; canal_id FK; enviar_em; estado
- WEBHOOK: `webhook_id` PK; guild_id FK; canal_id FK; url_hash

## Moderação
### PUNICAO / AVISO / EVENTO_MODERACAO
- PUNICAO: `punicao_id` PK; guild_id FK; membro (guild_id, usuario_id) FK; tipo; motivo; autor_id FK; inicio; fim
- AVISO: `aviso_id` PK; guild_id FK; usuario_id FK; motivo; autor_id FK; criado_em
- EVENTO_MODERACAO: `evento_id` PK; guild_id FK; tipo; detalhe (JSON); criado_em

## Memória organizada
### MENSAGEM_ARQUIVADA / ANEXO_ARQUIVADO
- MENSAGEM_ARQUIVADA: `mensagem_id` PK; guild_id FK; canal_id FK; autor_id FK; conteudo; enviada_em
- ANEXO_ARQUIVADO: `anexo_id` PK; mensagem_id FK; guild_id FK; nome; local_armazenamento; tamanho

## Engajamento
### LOJA / ITEM / RESGATE / PARCEIRO / BAU
- ITEM_LOJA: `item_id` PK; guild_id FK; nome; preco_xp; estoque
- RESGATE: `resgate_id` PK; guild_id FK; usuario_id FK; item_id FK; resgatado_em
- PARCEIRO: `parceiro_id` PK; guild_id FK; nome; rede_social
- ALERTA_SOCIAL: `alerta_id` PK; parceiro_id FK; canal_id FK; publicado_em
- BAU_SONHOS: `bau_id` PK; guild_id FK; meta; acumulado; estado

## Premium e conta
### PLANO / ASSINATURA / KEY / PAGAMENTO
- PLANO: `plano_id` PK; nome (Básico/Completo); preco
- ASSINATURA: `assinatura_id` PK; guild_id FK; plano_id FK; inicio; fim; estado
- KEY_PREMIUM: `key_id` PK; codigo_hash; plano_id FK; ativada_por FK; ativada_em
- INSIGNIA: `insignia_id` PK; usuario_id FK; tipo; concedida_em
- RECOMPENSA (daily/drop): `recompensa_id` PK; usuario_id FK; tipo; valor; resgatada_em
- PAGAMENTO: `pagamento_id` PK; assinatura_id FK; valor; estado; pago_em

## Governança
### AUDITORIA / PATCH_NOTE / AMBIENTE
- AUDITORIA: `auditoria_id` PK; guild_id FK (nulo = interno); usuario_id FK; acao; detalhe (JSON); criado_em
- PATCH_NOTE: `versao` PK; texto; publicado_em
- AMBIENTE: `ambiente_id` PK; nome (dev/tst/hml/prd); url

## Relacionamentos principais (cardinalidade)
- COMUNIDADE 1—N MEMBRO; USUARIO 1—N MEMBRO (N—N via MEMBRO)
- COMUNIDADE 1—1 CONFIGURACAO_SERVIDOR; 1—N CANAL, CARGO, PAINEL_CARGO, EMBED_TEMPLATE, MENSAGEM_AGENDADA, PUNICAO, AVISO, MENSAGEM_ARQUIVADA, ITEM_LOJA, PARCEIRO, ASSINATURA, AUDITORIA
- PAINEL_CARGO 1—N BOTAO_CARGO; CARGO 1—N BOTAO_CARGO
- USUARIO 1—N SESSAO, CONCESSAO, TOKEN, RESGATE, INSIGNIA, RECOMPENSA
- PERFIL N—N PERMISSAO; PERMISSAO N—N FUNCIONALIDADE; USUARIO N—N PERFIL; USUARIO N—N EMPRESA
- ORDEM_SERVICO 1—N TOKEN
- EMBED_TEMPLATE 1—N MENSAGEM_AGENDADA
- MENSAGEM_ARQUIVADA 1—N ANEXO_ARQUIVADO
- ITEM_LOJA 1—N RESGATE; PARCEIRO 1—N ALERTA_SOCIAL
- PLANO 1—N ASSINATURA, KEY_PREMIUM; ASSINATURA 1—N PAGAMENTO

## Leitura para decisão (Michel + Cléo)
- **Relacional forte:** ASSINATURA, PAGAMENTO, AUDITORIA, RBAC/matriz (PERFIL, PERMISSAO, CONCESSAO, TOKEN), MEMBRO/XP.
- **Documento flexível:** CONFIGURACAO_SERVIDOR (toggles), EMBED_TEMPLATE (conteúdo), MENSAGEM_ARQUIVADA.
- **Em aberto:** SGBD definitivo, retenção da auditoria, sessão persistida, catálogo real da matriz, preço final dos planos.

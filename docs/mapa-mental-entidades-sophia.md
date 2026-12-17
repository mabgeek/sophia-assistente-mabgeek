# Sophia — entidades de negócio para o mapa mental no Miro
*Levantado em 17/12/2026 a pedido de Michel, a partir do GitHub `mabgeek/sophia-assistente-mabgeek` (docs/ conferidos hoje: arquitetura AWS, estudo AWS, avaliação Keycloak, matriz de responsabilidade) e da wiki lida em 16/12. Destino: quadro MER-SOPHIA-BOT no Miro (organização Cléo Nascimento), hoje vazio. Não é o MER aprovado — decisão Michel + Cléo.*

## Estrutura do mapa mental (centro → ramos → entidades)

**CENTRO: SOPHIA — entidades de negócio** (tudo isolado por `guild_id`)

### 1. Comunidade e configuração
- Servidor/Comunidade (guild)
- Configuração do servidor (prefixo, canais, autorole, toggles)
- Canal
- Cargo
- Painel de cargos por reação
- Botão de cargo

### 2. Pessoas e acesso
- Usuário Discord (SSO)
- Membro (usuário × comunidade)
- Membro do time
- Sessão / dispositivo
- Perfil RBAC (admin, operator, auditor, viewer)
- Permissão
- Funcionalidade
- Empresa
- Usuário × Empresa
- Catálogo de acesso
- Concessão
- Token (hash)
- Ordem de serviço

### 3. Comunicação
- Embed / Template
- Mensagem agendada
- Boas-vindas / despedida
- Webhook

### 4. Moderação
- Punição
- Aviso
- Evento de moderação
- Armadilha de convites

### 5. Memória organizada
- Mensagem arquivada
- Anexo arquivado
- Arquivo organizado

### 6. Engajamento
- XP texto/voz
- Nível / ranking
- Alerta social
- Evento de reações
- Loja de Bugigangas / item
- Parceiro
- Baú de Sonhos

### 7. Premium e conta
- Plano Premium (Básico/Completo)
- Assinatura
- Key Premium
- Insígnia
- Daily / Drop
- Pagamento

### 8. Governança
- Auditoria
- Patch note
- Ambiente (dev/tst/hml/prd)

## Texto pronto para colar no Miro (um ramo por vez, com Tab/Enter no mapa mental)
```
Sophia — entidades de negócio
	Comunidade e configuração
		Servidor (guild)
		Configuração do servidor
		Canal
		Cargo
		Painel de cargos por reação
		Botão de cargo
	Pessoas e acesso
		Usuário Discord
		Membro
		Membro do time
		Sessão / dispositivo
		Perfil RBAC
		Permissão
		Funcionalidade
		Empresa
		Usuário x Empresa
		Catálogo de acesso
		Concessão
		Token
		Ordem de serviço
	Comunicação
		Embed / Template
		Mensagem agendada
		Boas-vindas / despedida
		Webhook
	Moderação
		Punição
		Aviso
		Evento de moderação
		Armadilha de convites
	Memória organizada
		Mensagem arquivada
		Anexo arquivado
		Arquivo organizado
	Engajamento
		XP texto/voz
		Nível / ranking
		Alerta social
		Evento de reações
		Loja de Bugigangas
		Parceiro
		Baú de Sonhos
	Premium e conta
		Plano Premium
		Assinatura
		Key Premium
		Insígnia
		Daily / Drop
		Pagamento
	Governança
		Auditoria
		Patch note
		Ambiente
```

## Fonte no GitHub (o que sustenta cada ramo)
- Matriz de responsabilidade (`docs/matriz-responsabilidade-sophia.md`): usuário, empresa, usuário×empresa, perfil/permissão, catálogo de acesso, concessão, token × ordem de serviço.
- Avaliação Keycloak (`docs/avaliacao-keycloak-sophia.md`): identidade externa, sessão, provedor de login — sem acoplar a matriz.
- Wiki (16/12): servidor/configuração, painéis de cargo, embeds/agendamento, moderação, arquivamento, XP/loja/parceiros/baú, premium/keys/insígnia/daily/drops, auditoria, RBAC do painel.
- Arquitetura/estudo AWS: ambiente, operação — sem entidade de negócio nova.
- ⚠️ O `docs/data-model.md` citado na wiki (MER proposta) não está na árvore visível do repositório; se ele aparecer, este levantamento deve ser conferido contra ele.

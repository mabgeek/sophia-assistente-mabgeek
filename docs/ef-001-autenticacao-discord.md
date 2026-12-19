# ESPECIFICAÇÃO FUNCIONAL — FN 001 AUTENTICAÇÃO DISCORD
**Sophia — Assistente MAB GEEK · Versão 2.0 (19/12/2026)**
Refeita com o conceito de épicos e histórias e com as telas do protótipo intercaladas.
Protótipo: https://muse.ai/s/sophia-telas-do-painel-wxl76xjxbxzbxerxy/6UENjFS4FKWOb1Gd_kwxYy5fWBviJjjnOXfgA0eeR8I

| Campo | Valor |
|---|---|
| Código | FN 001 |
| Status | Em validação |
| Solicitante | Cléo Nascimento (19/12/2026, #requisitos-sophia-assistente) |
| Autor | Michel Piroutek (via Lume) |
| Prioridade | Must |

## Como está organizada (épicos e histórias)
- **Épico** = grande fatia do produto, em linguagem de negócio, várias sprints, agrupa histórias.
- **Funcionalidade** = experiência completa do produto, semanas.
- **História de usuário** = ação de um ator com valor, dias até uma sprint.
- **Tarefa** = passo técnico (front/back), não é história.

```
ÉPICO EP-01 Acesso seguro à Sophia
├─ Funcionalidade F-01 Entrar com Discord (SSO)
│  ├─ HU01 Entrar com a conta Discord
│  ├─ HU02 Cancelar ou trocar de conta na autorização
│  └─ HU03 Entender o que a Sophia acessa (escopos)
├─ Funcionalidade F-02 Escolher o servidor
│  ├─ HU04 Ver só os servidores que posso configurar
│  ├─ HU05 Buscar e favoritar servidor
│  └─ HU06 Convidar a Sophia para servidor novo (fluxo separado do login)
└─ Funcionalidade F-03 Sessão e permissões no painel
   ├─ HU07 Acessar o painel conforme meu papel
   ├─ HU08 Sair e encerrar a sessão
   └─ HU09 Ter meus acessos registrados (auditoria)
```

## ÉPICO EP-01 — Acesso seguro à Sophia
**Objetivo de negócio:** só quem administra um servidor acessa o painel dele, usando a conta Discord que já tem, sem senha nova.
**Fora do escopo:** cadastro e-mail/senha, MFA próprio, token do bot, premium, módulos do painel.

### Funcionalidade F-01 — Entrar com Discord (SSO)

> **Figura 1 — Página principal (protótipo):** hero “Oi, eu sou a Sophia”, mascote de cabelo roxo, botões “Convidar a Sophia”, “Saiba mais” e “Painel de controle”; topo com “Entrar com Discord”. Os três caminhos ficam separados: convidar o bot ≠ entrar no painel.
> *(imagem: tela inicial do protótipo — ver link acima, seção hero)*

**HU01 — Entrar com a conta Discord**
Como administrador de servidor, quero entrar no painel com minha conta Discord, para não criar outra senha.
- RF01 Botão “Entrar com Discord” no topo e no CTA final; “Painel de controle” leva ao mesmo fluxo.
- RF02 Redirecionar à autorização OAuth2 do Discord (escopos do protótipo: identify + email + guilds — a validar se e-mail é necessário).
- RF03 Validar retorno (state anti-CSRF, código de uso único) antes de criar sessão.
- Aceite: autorizado → sessão criada e tela “Seus Servidores”; retorno adulterado → recusado.

> **Figura 2 — Autorização no Discord (protótipo):** cartão “Sophia quer acessar sua conta Discord”, conta conectada, escopos marcados (nome/avatar, e-mail, servidores), aviso de redirecionamento para o Painel de Controle, botões Cancelar/Autorizar e aviso de que o app não lê nem envia mensagens.
> *(imagem: tela de autorização do protótipo)*

**HU02 — Cancelar ou trocar de conta**
Como usuário, quero cancelar a autorização ou trocar de conta (“Não é você?”), para não entrar com a conta errada.
- RF04 Cancelar volta à página principal sem sessão.
- RF05 “Não é você?” permite trocar a conta no Discord [no protótipo é só aviso — implementar de verdade].
- Aceite: cancelar não cria sessão nem registro de acesso concedido.

**HU03 — Entender o que a Sophia acessa**
Como usuário, quero ver claramente os escopos e os links de privacidade/termos, para autorizar com confiança.
- RF06 Exibir escopos em linguagem simples e o que o app não pode fazer.
- RF07 Links reais de política de privacidade e termos [no protótipo são avisos — publicar páginas].
- Aceite: escopos exibidos = escopos solicitados; links abrem as páginas.

### Funcionalidade F-02 — Escolher o servidor

> **Figura 3 — Seus Servidores (protótipo):** busca, contadores (configuráveis/total, favoritos), cards com ícone, membros, selo de papel (Dono/Administrador/Moderador), favorito e botão “Configurar”; servidor sem a Sophia mostra “Convidar a Sophia”; banner Casa da Sophia.
> *(imagem: tela de seleção de servidores do protótipo)*

**HU04 — Ver só os servidores que posso configurar**
Como administrador, quero ver apenas servidores onde tenho papel de acesso e a Sophia está presente, para não enxergar dados de outros.
- RF08 Listar guilds do usuário ∩ guilds com Sophia ∩ papel autorizado, isoladas por `guild_id` (RN01).
- RF09 Regra do protótipo: só admins do servidor acessam o painel dele [a validar papéis exatos: Dono/Administrador/Moderador/Membro].
- RF10 Sem servidor acessível: mensagem explicando e caminho para convidar a Sophia.
- Aceite: membro comum não configura servidor; nenhum card cruza comunidades.

**HU05 — Buscar e favoritar servidor**
Como administrador de vários servidores, quero buscar e favoritar, para chegar rápido ao que uso.
- RF11 Busca por nome; RF12 favorito persiste por usuário.
- Aceite: busca filtra sem recarregar sessão; favorito permanece no próximo acesso.

**HU06 — Convidar a Sophia (separado do login)**
Como dono de servidor novo, quero convidar o bot, entendendo que é ação separada da autenticação.
- RF13 Convite do bot é OAuth distinto do login; sucesso retorna à seleção de servidores.
- Aceite: entrar com Discord não instala bot; convidar não cria sessão de painel por si só.

> **Figura 4 — Convite do bot + sucesso (protótipo)** e **Figura 5 — Onboarding Casa da Sophia** (Convite → Contas → Avisos → Regras → Boas-vindas): fluxos vizinhos, fora do FN 001, citados para não confundir com autenticação.
> *(imagens: diálogo de convite e onboarding do protótipo)*

### Funcionalidade F-03 — Sessão e permissões no painel

> **Figura 6 — Painel do servidor (protótipo):** menu lateral (Visão geral, Boas-vindas, Moderação, Notícias, Comandos, Cargos e níveis, Automações, Logs, Configurações) e cards de módulos.
> **Figura 7 — Matriz de Permissões (protótipo):** papel × recurso (Dono/Administrador/Moderador/Membro).
> *(imagens: visão geral e permissões do protótipo)*

**HU07 — Acessar conforme meu papel**
Como operador, quero que o painel respeite meu papel (RBAC), para não executar o que não é minha alçada.
- RF14 Aplicar matriz papel × recurso em toda ação (RN02) [a definir: papel global ou por servidor; protótipo sugere por servidor].
- RF15 Menu e ações indisponíveis ocultos ou desabilitados com explicação.
- Aceite: moderador não altera o que é só de administrador; tentativa negada é registrada.

**HU08 — Sair e encerrar a sessão**
Como usuário, quero sair do painel, para proteger o acesso.
- RF16 “Sair” no menu da conta encerra a sessão e volta à página principal com “Entrar com Discord”.
- RF17 Sessão expira no prazo definido [a definir: persistida ou em memória; prazo].
- Aceite: após sair, voltar pelo navegador não reabre o painel.

**HU09 — Acessos registrados**
Como responsável pela comunidade, quero auditoria de entradas, saídas e negações, para governança.
- RF18 Registrar pessoa, servidor, data/hora e resultado (RN03) [a definir retenção].
- Aceite: entrada, saída, falha e negação consultáveis por papel autorizado.

## Requisitos não funcionais
- RNF01 Tokens só no servidor; cookie HttpOnly/Secure/SameSite; anti-CSRF.
- RNF02 Erro e carregamento do SSO com telas próprias [citados no protótipo, ainda não exibidos — desenhar].
- RNF03 Discord indisponível: mensagem clara, sem sessão parcial.
- RNF04 Privacidade/LGPD: mínimo necessário; justificar escopo de e-mail ou removê-lo.
- RNF05 Desempenho do retorno: até [a definir] segundos.
- RNF06 Consistência: corrigir inconsistências do protótipo (contadores que mudam, dois shells de painel, Premium Pessoal dentro do servidor).

## Regras de negócio ligadas
RN01 Isolamento por comunidade → HU04 · RN02 Acesso por perfil → HU07 · RN03 Auditoria → HU09 · RN04 Sessão via SSO Discord → HU01/HU08.

## Decisões em aberto
1. Escopo de e-mail é necessário? 2. Papéis que acessam o painel. 3. RBAC por servidor ou global. 4. Sessão persistida e prazo. 5. Retenção de auditoria. 6. Telas de erro/carregamento do SSO. 7. Páginas de privacidade/termos.

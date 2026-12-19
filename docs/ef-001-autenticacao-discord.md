# ESPECIFICAÇÃO FUNCIONAL — FN 001 AUTENTICAÇÃO DISCORD
**Sophia — Assistente MAB GEEK**

| Campo | Valor |
|---|---|
| Código | FN 001 |
| Título | Autenticação Discord (SSO) |
| Épico | Acesso e conta |
| Autor | Michel Piroutek (via Lume) |
| Versão | 1.0 — 19/12/2026 |
| Status | Em validação (solicitada por Cléo Nascimento em 19/12/2026 no canal #requisitos-sophia-assistente) |
| Prioridade MoSCoW | Must |

## 1. Objetivo e escopo
**Necessidade do negócio:** somente pessoas autorizadas devem administrar comunidades na Sophia; a identidade da pessoa é a conta do Discord que ela já usa, sem criar senha nova na Sophia.
**Dentro do escopo:** entrar no painel web com a conta Discord (SSO/OAuth2), identificar a pessoa e as comunidades (guilds) a que ela tem acesso, aplicar o perfil RBAC, manter e encerrar a sessão, registrar auditoria de acesso.
**Fora do escopo:** cadastro com e-mail/senha, autenticação do bot no Discord (token do bot), premium/keys, moderação e demais funções do painel.

## 2. Atores e pré-condições
- **Administrador/operador da comunidade** — pessoa com conta Discord e acesso a pelo menos uma comunidade atendida pela Sophia.
- **Sophia (painel web)** — inicia o fluxo OAuth2 e cria a sessão.
- **Discord** — provedor de identidade (OAuth2).
- Pré-condição: bot Sophia presente na comunidade e pessoa com permissão definida [a definir: quais permissões do Discord habilitam o acesso ao painel].

## 3. Histórias de usuário
- **HU01** — Como administrador de comunidade, quero entrar no painel com minha conta Discord, para não criar nem lembrar outra senha.
- **HU02** — Como administrador, quero ver apenas as comunidades às quais tenho acesso, para não enxergar nem alterar dados de outras comunidades.
- **HU03** — Como operador, quero que minhas ações respeitem meu perfil (RBAC), para não executar o que não é da minha alçada.
- **HU04** — Como administrador, quero sair do painel e encerrar minha sessão, para proteger o acesso em computador compartilhado.

## 4. Requisitos funcionais
- **RF01** — O sistema deve oferecer “Entrar com Discord” na tela inicial do painel.
- **RF02** — Ao acionar, o sistema deve redirecionar para a autorização OAuth2 do Discord solicitando apenas os escopos necessários [a definir: escopos exatos, ex. `identify` e `guilds`].
- **RF03** — Após autorização, o sistema deve validar o retorno (state anti-CSRF e código de autorização) antes de criar sessão; retorno inválido deve ser recusado com mensagem clara.
- **RF04** — O sistema deve identificar a pessoa pelo ID Discord e registrar/atualizar seu cadastro (nome de exibição e avatar) sem armazenar a senha do Discord.
- **RF05** — O sistema deve listar somente as comunidades (guilds) em que a pessoa tem acesso e a Sophia está presente, isoladas por `guild_id`.
- **RF06** — O sistema deve aplicar o perfil RBAC da pessoa (admin/operator/auditor/viewer) a cada ação no painel [a definir: perfil global ou por comunidade].
- **RF07** — Pessoa sem comunidade acessível deve ver mensagem explicando que não há comunidade disponível e como solicitar acesso, sem acesso a dados.
- **RF08** — Se a pessoa negar a autorização no Discord, o sistema deve voltar à tela inicial com mensagem amigável, sem criar sessão.
- **RF09** — O sistema deve manter a sessão pelo prazo definido e renovar/expirar conforme a regra [a definir: sessão persistida ou só em memória; prazo de expiração].
- **RF10** — O sistema deve oferecer “Sair”, encerrando a sessão no painel imediatamente.
- **RF11** — O sistema deve registrar em auditoria: entrada, saída, falha de autenticação e acesso negado, com pessoa, comunidade (quando houver), data/hora e resultado.
- **RF12** — Tokens de acesso do Discord devem ficar somente no servidor, nunca expostos no navegador além do cookie de sessão protegido.

## 5. Fluxos
**Principal:** abrir painel → “Entrar com Discord” → autorizar no Discord → retorno validado → sessão criada → lista de comunidades acessíveis → selecionar comunidade → painel conforme perfil RBAC.
**Alternativos/exceções:** autorização negada (RF08); sem comunidade acessível (RF07); retorno inválido/adulterado (RF03); Discord indisponível — mensagem de indisponibilidade temporária e nova tentativa, sem sessão parcial; sessão expirada — retorno à tela de entrada com aviso.

## 6. Regras de negócio (propostas a validar)
- **RN04 — Sessão do painel** (Acesso): acesso ao painel somente via SSO Discord; sem login local. Implementada por RF01–RF04, RF09, RF10. [A definir: sessão persistida e prazo.]
- **RN01 — Isolamento por comunidade** (Acesso/dados): toda consulta e ação é isolada pelo `guild_id`; nenhuma tela cruza comunidades. Implementada por RF05.
- **RN02 — Acesso por perfil** (Acesso): cada ação exige perfil RBAC autorizado. Implementada por RF06. [A definir: global ou por comunidade.]
- **RN03 — Auditoria de ações** (Governança): acessos e negações geram registro de auditoria. Implementada por RF11. [A definir: prazo de retenção.]

## 7. Dados e validações
- Pessoa: `discord_user_id` (chave), nome de exibição, avatar, último acesso.
- Sessão: identificador, pessoa, criação, expiração, comunidade selecionada.
- Vínculo pessoa–comunidade–perfil: `guild_id`, `discord_user_id`, perfil RBAC.
- Validações: `state` OAuth2 conferido; código de autorização de uso único; cookie de sessão `HttpOnly`, `Secure` e `SameSite` [a definir valores finais com a equipe técnica].

## 8. Telas e interface
- Tela inicial com botão “Entrar com Discord” e texto curto do que será acessado.
- Estados: carregando (retorno do Discord), erro de autorização, sem comunidade acessível, sessão expirada.
- Cabeçalho do painel com nome/avatar da pessoa, comunidade selecionada e “Sair”.

## 9. Integrações
- **Discord OAuth2:** autorização, identidade e guilds da pessoa. Falha do Discord não deve criar sessão nem vazar erro técnico ao usuário.
- **Painel web Sophia:** consome a sessão e o perfil RBAC em todas as telas.

## 10. Requisitos não funcionais
- **RNF01 Segurança:** tokens só no servidor; cookie protegido; proteção anti-CSRF no fluxo OAuth2.
- **RNF02 Desempenho:** retorno do Discord até o painel exibido em até [a definir] segundos em condições normais.
- **RNF03 Disponibilidade:** indisponibilidade do Discord gera mensagem clara, sem perda de dados.
- **RNF04 Privacidade:** coletar o mínimo do Discord; não armazenar senha; dados pessoais conforme LGPD [a definir: base legal e retenção].
- **RNF05 Auditoria:** registros de acesso retidos por [a definir] e consultáveis por perfil auditor/admin.
- **RNF06 Usabilidade:** entrada em no máximo 2 cliques a partir da tela inicial (botão + autorização).

## 11. Critérios de aceite
1. Pessoa autorizada entra com Discord e vê só suas comunidades.
2. Pessoa sem comunidade acessível não acessa dados e entende o motivo.
3. Negar autorização no Discord não cria sessão.
4. Retorno adulterado é recusado.
5. Perfil viewer não executa ação de admin (tentativa registrada).
6. “Sair” encerra a sessão; voltar pelo navegador não reabre o painel.
7. Entrada, saída, falha e negação constam na auditoria.

## 12. Rastreabilidade
HU01 → RN04 → RF01–RF04 → aceite 1, 3, 4 · HU02 → RN01 → RF05, RF07 → aceite 1, 2 · HU03 → RN02 → RF06 → aceite 5 · HU04 → RN04 → RF09, RF10 → aceite 6 · RN03 → RF11 → aceite 7.

## 13. Decisões em aberto (para Cléo/Michel)
1. Permissões do Discord que habilitam acesso ao painel.
2. Escopos OAuth2 exatos.
3. Perfil RBAC global ou por comunidade.
4. Sessão persistida ou em memória; prazo de expiração.
5. Retenção da auditoria e dados pessoais (LGPD).
6. Meta de desempenho do retorno (RNF02).

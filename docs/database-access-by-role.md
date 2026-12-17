# Acesso ao banco de dados da Sophia por perfil

> **Sem credenciais neste documento.** Aqui ficam apenas perfis, permissões e o fluxo de solicitação. Senha, token, string de conexão com segredo, chave ou dump **nunca** entram no Git, na Wiki, em PR, issue, chat ou planilha compartilhada. A credencial individual é provisionada pela **infraestrutura** e entregue pelo cofre/canal seguro oficial definido por ela.

Última revisão: dezembro de 2026.

## Objetivo e escopo

Definir quem pode acessar os bancos da Sophia (MongoDB e PostgreSQL, conforme [database.md](database.md) e [data-model.md](data-model.md)), em qual ambiente, com qual nível de permissão e quem aprova, provisiona, revisa e revoga esse acesso.

Perfis cobertos: **QA**, **arquitetos**, **Tech Leader (TL)**, **sustentação** e **DBA**. A **infraestrutura** não é um perfil de uso do dado: é quem **provê** o acesso aprovado (conta, rede e entrega segura da credencial).

A conta de serviço da aplicação é separada das contas humanas, pertence ao ambiente e não deve ser usada por pessoas para consulta ou manutenção.

## Princípios

1. **Menor privilégio:** cada pessoa recebe só o necessário para a tarefa, no ambiente necessário e pelo prazo necessário.
2. **Conta individual e rastreável:** nada de usuário compartilhado por equipe ou perfil; toda ação precisa ter dono nos logs de auditoria.
3. **Produção é exceção:** acesso humano a produção é temporário, justificado, aprovado e registrado; a rotina é trabalhar em desenvolvimento, teste e homologação.
4. **Separação de responsabilidades:** quem pede não aprova o próprio acesso; quem aprova não provisiona; a infra provisiona apenas o que foi aprovado.
5. **Mudança estrutural por processo:** DDL, migration e correção de dados seguem PR/revisão e, em produção, a janela/GMUD aplicável — nunca ajuste manual ad hoc direto no banco.
6. **Dado pessoal com cuidado (LGPD):** preferir dado mascarado, agregado ou de teste; exportar dado de produção exige justificativa, aprovação e destino seguro.
7. **Segredo fora do repositório:** no Git/Wiki só podem aparecer nomes de variáveis de ambiente (por exemplo, os nomes já citados em [database.md](database.md)), nunca valores.

## Matriz resumida por ambiente

Legenda: **R** = leitura · **W** = escrita de dados · **DDL** = alteração de estrutura · **ADM** = administração do banco (roles, grants, backup/restore, parâmetros) · **T** = temporário, com aprovação e prazo · **—** = sem acesso direto.

| Perfil | Desenvolvimento | Teste | Homologação | Produção |
|---|---|---|---|---|
| QA | R/W em dados de teste | R/W em dados de teste | R | — (R mascarada **T**, só com aprovação) |
| Arquitetos | R (schema e dados de teste) | R | R | R mascarada/agregada **T**; sem W e sem DDL direto |
| Tech Leader (TL) | R/W quando necessário | R | R | R **T** justificada; aprova acessos e migrations |
| Sustentação | R | R | R | R limitada **T** para incidente; W corretiva só por script revisado |
| DBA | ADM | ADM | ADM | ADM, com conta administrativa separada e auditoria |
| Infraestrutura | Provê conta/rede | Provê conta/rede | Provê conta/rede | Provê conta/rede; sem uso do dado de negócio por padrão |

Produção blue/green segue a mesma regra nos dois lados: trocar de cor não amplia permissão de ninguém.

## Perfis em detalhe

### QA

- **Pode:** consultar e preparar massa de dados de teste em desenvolvimento e teste; ler homologação para validar cenários; conferir resultado de migration em teste/homologação.
- **Não pode:** acessar produção por rotina, alterar estrutura (DDL), apagar dados em massa, usar conta da aplicação ou compartilhar credencial.
- **Exceção:** leitura mascarada e temporária em produção somente para investigar defeito que não reproduz em outro ambiente, com aprovação do TL e do DBA.

### Arquitetos

- **Pode:** ler schema, índices, coleções/tabelas e metadados; consultar desenvolvimento, teste e homologação; propor modelo de dados, índices e migrations por PR, com revisão do DBA e do TL.
- **Não pode:** aplicar DDL direto em homologação/produção, escrever em produção ou usar acesso de leitura para exportar dado pessoal sem aprovação.
- **Exceção:** leitura mascarada/agregada e temporária em produção para diagnóstico de arquitetura/performance, aprovada pelo TL e pelo DBA.

### Tech Leader (TL)

- **Pode:** aprovar (ou recusar) solicitações de acesso e migrations; ler desenvolvimento, teste e homologação; solicitar leitura temporária e justificada em produção.
- **Responsabilidades:** garantir menor privilégio e prazo, revisar acessos ativos periodicamente e pedir revogação de quem trocou de função ou saiu do projeto.
- **Não pode:** aprovar o próprio acesso, compartilhar credencial, contornar o fluxo por urgência sem registro posterior ou autorizar segredo em documento.

### Sustentação

- **Pode:** ler dados operacionais necessários ao atendimento em teste/homologação; em incidente de produção, usar leitura limitada e temporária vinculada ao chamado.
- **Escrita corretiva:** somente por script revisado (PR ou roteiro aprovado pelo TL/DBA), com backup/rollback definido e registro do antes/depois; em produção, dentro da janela/GMUD aplicável.
- **Não pode:** DDL ad hoc, correção manual sem registro, acesso permanente de escrita em produção ou uso da conta da aplicação.

### DBA

- **Pode:** administrar MongoDB e PostgreSQL (roles, grants, parâmetros, índices, backup/restore, retenção e performance) em todos os ambientes, com conta administrativa individual e separada da conta de uso diário.
- **Responsabilidades:** definir o grant mínimo de cada solicitação aprovada, executar ou acompanhar DDL/migration em homologação e produção, manter auditoria ativa e apoiar a revisão periódica de acessos.
- **Não pode:** conceder acesso sem aprovação registrada, usar a conta administrativa para tarefa comum, compartilhar credencial ou registrar segredo em Git/Wiki/chamado.

### Infraestrutura (quem provê o acesso)

- **Provê:** instância/cluster, rede (VPN/firewall/security group ou equivalente), conta individual, prazo de expiração e entrega da credencial pelo cofre/canal seguro oficial.
- **Executa:** criação, alteração, expiração e revogação exatamente como aprovado; confirma a conclusão no chamado **sem** colar a credencial.
- **Não faz:** aprovar o mérito do acesso, ampliar permissão por conta própria ou acessar dado de negócio por padrão. Se algo aprovado for tecnicamente inviável ou inseguro, devolve ao TL/DBA com o motivo.

## Como solicitar acesso

Abrir chamado/solicitação pelo canal oficial definido pela infraestrutura, informando **sem nenhuma credencial**:

- nome completo e usuário corporativo/GitHub da pessoa;
- perfil (QA, arquiteto, TL, sustentação ou DBA);
- ambiente (desenvolvimento, teste, homologação ou produção) e banco (MongoDB ou PostgreSQL);
- nível pedido (leitura, escrita em dados de teste, DDL/migration ou administração);
- justificativa ligada a tarefa, defeito ou incidente;
- prazo de uso e data de expiração desejada;
- aprovadores: TL sempre; DBA também quando envolver produção, DDL ou administração.

### Fluxo

1. **Solicitante** abre o pedido com os dados acima.
2. **TL** avalia necessidade, ambiente, nível e prazo (menor privilégio).
3. **DBA** valida o grant mínimo quando houver produção, DDL ou administração.
4. **Infraestrutura provê** conta individual, rede e expiração, e entrega a credencial pelo cofre/canal seguro oficial.
5. **Solicitante** confirma o primeiro acesso no chamado, sem registrar a credencial.
6. **Infraestrutura/DBA** revogam ou expiram o acesso ao fim do prazo; renovação é nova solicitação.

## Emergência (break-glass)

Em incidente grave, o TL pode autorizar acesso temporário imediato de sustentação ou DBA, com prazo curto e registro no chamado do incidente. Encerrado o incidente, o acesso é revogado, as ações são revisadas nos logs e a justificativa fica registrada. Emergência não vira acesso permanente.

## Revisão, expiração e revogação

- Acesso temporário expira na data aprovada; sem renovação aprovada, a infra revoga.
- TL e DBA revisam os acessos ativos periodicamente (ao menos a cada trimestre) e sempre que alguém muda de perfil, de equipe ou sai do projeto.
- Credencial suspeita de vazamento: revogar/rotacionar imediatamente pela infra/DBA, registrar o incidente e só então emitir nova credencial pelo canal seguro.
- Logs de auditoria de produção são consultados em incidente e na revisão periódica; ausência de log é tratada como falha a corrigir, não como permissão implícita.

## Proibições

- Colocar senha, token, chave, string de conexão com segredo ou dump de produção em Git, Wiki, PR, issue, chat, e-mail ou planilha.
- Compartilhar conta ou credencial entre pessoas, ou usar a conta de serviço da aplicação.
- Acessar produção por conveniência quando teste/homologação resolve.
- Alterar estrutura ou corrigir dado de produção manualmente, sem PR/script revisado, backup/rollback e registro.
- Exportar dado pessoal de produção para máquina local ou ferramenta não aprovada.

## Documentos relacionados

- [Banco de dados](database.md) — MongoDB + PostgreSQL (hybrid), fallback JSON e nomes das variáveis de ambiente.
- [Modelo de dados](data-model.md) — MER, coleções e tabelas.
- [Segurança](security.md) — segredos, rotação, 2FA, RBAC e backup.
- [Time e papéis](team-and-roles.md) — responsabilidades de TL, revisores e demais perfis.
- [Pipelines e ambientes](pipelines.md) — desenvolvimento, teste, homologação e produção blue/green, gates e GMUD.
- [Operação](operations.md) — rotina operacional e troubleshooting.
- Wiki: [Acesso ao banco por perfil](wiki/Acesso-ao-banco-por-perfil.md) — resumo desta página na Wiki versionada.

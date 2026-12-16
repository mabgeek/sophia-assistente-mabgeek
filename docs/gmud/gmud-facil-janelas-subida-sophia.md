# GMUD fácil da Sophia + política de janelas de subida

> Versão simples, para leitura rápida, do GMUD completo em
> [`gmud-esteiras-sophia.md`](gmud-esteiras-sophia.md), com a pesquisa de
> políticas de janela de subida (estilo Spotify) adaptada ao tamanho da Sophia.
> **Status: proposta para aprovação de Sr. Cléo, Nones e TL.**
> Sem GMUD aprovado, sem as aprovações de Michel (arquiteto de negócios) e do Sr. Cléo (arquiteto de soluções) para ir a PRD, e sem os pré-requisitos AWS (IAM/MFA, role OIDC, EC2/EIP,
> domínio/DNS, segredos, GitHub Environments), **não se ativa deploy real em
> produção** — o gate `SOPHIA_DEPLOY_ENABLED` continua desligado.

## 1. O GMUD em uma frase

A Sophia sobe por esteiras (dev → teste → homologação → produção), e em
produção usa **blue/green**: a versão nova sobe primeiro na cor que **não**
está recebendo usuários, é testada sem tráfego real, e só depois vira a cor
ativa. Se der problema, volta-se o tráfego para a cor anterior — **sem novo
deploy**.

## 2. Como a Spotify faz (e o que copiamos)

A Spotify publica o processo dela em detalhe. O resumo honesto:

| Prática da Spotify | O que significa | Como fica na Sophia |
|---|---|---|
| **Cadência fixa, semanal** (app) | A subida tem dia/hora previsíveis; não é "quando ficar pronto" | Janelas fixas de produção (seção 3). Quem não ficou pronto espera a próxima janela — sem atrasar o trem nem correr |
| **Anéis de exposição** | Funcionários → alpha → beta → 1% dos usuários → 100% | Time em teste → homologação com Sr. Cléo/time → cor inativa sem tráfego (smoke) → virada → observação. Quando houver servidores piloto, eles são o nosso "1%" |
| **Mudança grande entra cedo no ciclo** | Infra/mudança grande mergeia no 1º dia, para ter mais tempo de teste | Mudança de infra/banco/domínio só entra no início da janela dedicada, nunca de última hora |
| **Depois do corte, só correção crítica** | Na branch de release não entra feature nova | Depois do corte da versão candidata, só correção crítica aprovada pelo TL; o resto vai para a próxima janela |
| **Deploy ≠ lançamento (feature flag)** | O código sobe desligado e liga depois, por grupo | Gate `SOPHIA_DEPLOY_ENABLED` e flags por funcionalidade/servidor: subir desligado, ligar aos poucos, desligar sem deploy se precisar |
| **Painel verde/amarelo/vermelho + estados** | Release Manager vê bugs bloqueantes, crashes e sign-offs; estados incluem "pausado" e "cancelado" | Checklist go/no-go (seção 4) com verde/amarelo/vermelho no canal; pausar ou cancelar a subida é decisão normal, não fracasso |
| **Backend com deploy contínuo** | Serviços de backend sobem muitas vezes ao dia via CI/CD, com testes automáticos | Dev/teste sobem livremente com CI verde; o rigor de janela vale para **produção**, não para o trabalho diário |
| **Mudança pequena e frequente** | Lote menor = menos risco por subida e rollback mais fácil | PR pequeno, uma mudança por vez em produção; nada de "big bang" acumulando semanas |

Fontes: Spotify Engineering, "How We Release the Spotify App" (Partes 1 e 2);
Spotify Engineering, produtividade DevOps/CI-CD (Tingle/Backstage) e
experimentação/feature flags (Confidence). Links na seção 7.

## 3. Política de janelas proposta para a Sophia

Horários em America/Sao_Paulo. A lógica: subir em horário de **baixo uso do
Discord** (manhã de dia útil) com o **time presente** para validar e voltar
atrás se precisar — nunca de madrugada, nunca na véspera de fim de semana.

| Tipo de subida | Janela | Quem aprova | Regra simples |
|---|---|---|---|
| Dev / teste | Livre, dias úteis | — (CI verde) | Subiu, testou, registrou |
| Homologação | Seg–qui, horário comercial | Dohko/Rebeca validam | Jornada completa atrás do proxy |
| **Produção normal** (correção/feature pequena, sem banco/domínio) | **Ter e qui, 10h–11h30** | TL + registro no canal | Corte da versão até 17h do dia anterior; anúncio no canal antes |
| **Produção grande** (infra, banco/contrato, domínio, sessão/permissões) | **Ter, qua ou qui, 10h**, janela dedicada | **Sr. Cléo + Nones + TL** (GMUD) | Plano + rollback escritos antes; observação de pelo menos 2h após a virada |
| **Emergencial / hotfix** (produção fora ou risco de dado/segurança) | Qualquer hora | TL + (Nones ou Sr. Cléo) | Correção mínima, comunicação imediata, revisão no próximo dia útil |
| **Rollback** | Qualquer hora | Quem estiver operando | Voltar a cor anterior nunca espera janela |

**Congelamento (não sobe produção):** sexta após 16h, fim de semana, véspera
de feriado, durante incidente aberto, em lançamento/campanha combinados, e
**sem validador presente** (se quem valida não está, a subida espera).

## 4. Go / no-go em 5 perguntas (antes de virar a cor)

1. **O que muda?** Versão/commit exato, CI verde (testes, Build Docker, Sonar).
2. **Quem valida?** Nome de quem fez a jornada completa em homologação/cor inativa.
3. **Como volta?** Rollback = tráfego para a cor anterior, testável sem deploy.
4. **Quem aprova?** Conforme a tabela da seção 3, registrado no canal/GMUD.
5. **Como sabemos que deu certo?** Healthcheck, bot respondendo, salvar atrás
   do Caddy, logs sem erro novo — e período de observação definido.

Se qualquer resposta for "não sei", é **no-go**: pausa, resolve, próxima janela.

## 5. Se der problema

Gatilhos de rollback: healthcheck falhando, login/salvar/sair quebrados, erro
relevante em log, impacto ao usuário acima do previsto, ou decisão de
Sr. Cléo/Nones/TL. Procedimento: voltar o tráfego para a cor anterior,
confirmar a jornada, avisar o canal com horário e motivo, preservar logs da
cor com problema e só tentar de novo com causa identificada e nova aprovação.

## 6. O que falta para a primeira subida real

1. Aprovação deste GMUD/política por Sr. Cléo, Nones e TL, **mais** as aprovações de Michel (arquiteto de negócios) e do Sr. Cléo (arquiteto de soluções) para ir a produção (PRD) — gate definido pelo Sr. Cléo em 2026-12-16.
2. Pré-requisitos AWS: IAM com MFA (só username, sem senha no Slack), role
   OIDC, EC2/Elastic IP, domínio/DNS `dash.sophia.com.br`, segredos fora do
   Git/Slack e GitHub Environments.
3. Admin copiar os workflows de `deploy/github-actions-*.yml` para
   `.github/workflows/` (a integração atual não tem permissão de workflows).
4. Primeira janela registrada aqui e anunciada no canal
   `#sophia-assistente-mabgeek`, com versão candidata e responsáveis.

## 7. Fontes da pesquisa

- Spotify Engineering — How We Release the Spotify App (Part 2):
  https://engineering.atspotify.com/2026/2/how-we-release-the-spotify-app-part-2
- Spotify Engineering — How We Improved Developer Productivity for Our DevOps Teams:
  https://engineering.atspotify.com/2020/8/how-we-improved-developer-productivity-for-our-devops-teams
- Spotify Engineering — Spotify's New Experimentation Platform (feature flags/rollouts):
  https://engineering.atspotify.com/2020/10/spotifys-new-experimentation-platform-part-1
- Spotify Community — How Spotify's mobile app release process works (cadência semanal, rollout gradual):
  https://community.spotify.com/forum/en/kb/articles/866-unknown

---

Elaborado por Paulo (infraestrutura), a pedido do Sr. Cléo, em 2026-12-16.
Documento completo: [`gmud-esteiras-sophia.md`](gmud-esteiras-sophia.md).

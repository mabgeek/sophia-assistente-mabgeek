# Jornada de venda de assinatura — site de desenhos animados

Especificação elaborada em 18/12/2026 a pedido do Michel, a partir da
descrição dele. É proposta para validar: nome do animê, planos, preços,
meios de pagamento e prazos ainda não foram informados e estão marcados
como [a definir]. Nada foi publicado nem enviado à equipe.

## 1. Visão e escopo
- **Objetivo**: vender assinatura de conteúdo de um animê a partir do Discord.
  A pessoa acessa o endereço pelo Discord, assiste à apresentação (apresentador
  + flashes do desenho), aciona o link de compra, informa dados e pagamento;
  validado o pagamento, a conta é criada e ela passa a receber divulgações e
  assistir aos desenhos completos.
- **Dentro do escopo**: página de apresentação, checkout, criação de conta,
  acesso ao conteúdo completo, divulgações ao assinante.
- **Fora do escopo** [a confirmar]: produção do vídeo, aplicativo móvel,
  venda avulsa de episódios, compartilhamento de conta.

## 2. Atores
- Visitante (vem do Discord), Assinante, Administrador do conteúdo,
  Gateway de pagamento, Plataforma (Discord/Sophia).

## 3. Histórias de usuário
- **HU01** Como visitante vindo do Discord, quero abrir o endereço e ver a
  apresentação do animê, para conhecer a história antes de decidir.
- **HU02** Como visitante, quero ver flashes do desenho intercalados com o
  apresentador, para sentir o estilo e a qualidade da animação.
- **HU03** Como visitante interessado, quero acionar o link de compra e ver
  planos e preços com clareza, para escolher a assinatura.
- **HU04** Como comprador, quero informar meus dados e meio de pagamento de
  forma simples e segura, para concluir a compra sem fricção.
- **HU05** Como comprador, quero receber confirmação do pagamento e da conta
  criada, para saber que deu certo e como acessar.
- **HU06** Como assinante, quero entrar com minha conta e assistir aos
  desenhos completos, para usufruir do que paguei.
- **HU07** Como assinante, quero receber as divulgações de novidades, para
  não perder lançamentos.
- **HU08** Como assinante, quero saber a situação da minha assinatura
  (vigência, renovação, cancelamento), para controlar meu gasto.
- **HU09** Como administrador, quero publicar desenhos e divulgações só para
  assinantes ativos, para proteger o conteúdo pago.

## 4. Requisitos funcionais
- **RF01** A página de apresentação deve ser acessível pelo endereço
  divulgado no Discord, sem exigir conta para assistir à apresentação.
- **RF02** A apresentação deve exibir o vídeo do apresentador intercalado com
  flashes do animê, com controles de play/pause e tela cheia.
- **RF03** A página deve exibir o link/botão de compra em destaque, com
  planos, preços, periodicidade e o que cada plano inclui [a definir].
- **RF04** O checkout deve coletar os dados do comprador (nome, e-mail e
  demais dados [a definir]) com validação de formato e mensagens claras.
- **RF05** O checkout deve aceitar os meios de pagamento definidos
  [a definir: Pix, cartão, boleto] por gateway, sem armazenar dados de cartão.
- **RF06** O sistema deve validar dados e pagamento junto ao gateway e
  informar sucesso, recusa ou pendência, com orientação do próximo passo.
- **RF07** Pagamento aprovado deve criar a conta do assinante vinculada ao
  e-mail informado e, se aplicável, ao usuário do Discord.
- **RF08** O assinante deve receber confirmação (e-mail e/ou Discord) com
  instruções de primeiro acesso e definição de senha.
- **RF09** Somente assinante com assinatura ativa deve acessar os desenhos
  completos; visitante vê apenas apresentação e flashes.
- **RF10** O sistema deve enviar divulgações (novos episódios, novidades)
  apenas a assinantes ativos, pelo canal definido [a definir].
- **RF11** O assinante deve consultar vigência, próximo vencimento e
  histórico de pagamentos da própria assinatura.
- **RF12** O sistema deve tratar renovação, inadimplência e cancelamento
  conforme as regras RN05–RN07, avisando o assinante a cada mudança.
- **RF13** O administrador deve cadastrar/publicar desenhos e divulgações,
  definindo visibilidade (público ou assinantes).

## 5. Requisitos não funcionais
- **RNF01 Segurança**: transmissão criptografada (HTTPS); senha com hash;
  dados de cartão nunca armazenados na plataforma.
- **RNF02 Privacidade/LGPD**: coletar só o necessário, com consentimento e
  finalidade declarada; direito de exclusão da conta e dos dados.
- **RNF03 Desempenho**: apresentação e desenhos com reprodução fluida na
  conexão comum do público [meta a definir]; página leve no celular.
- **RNF04 Disponibilidade**: acesso ao conteúdo pago sempre que o assinante
  quiser, com janelas de manutenção avisadas.
- **RNF05 Usabilidade**: compra em poucos passos, linguagem simples,
  acessível (legendas na apresentação [a confirmar]).
- **RNF06 Auditoria**: registro de compra, pagamento, criação de conta,
  acessos ao conteúdo pago e mudanças de assinatura.
- **RNF07 Proteção do conteúdo**: desenhos completos não acessíveis por link
  direto sem conta ativa; links de reprodução temporários [a definir].
- **RNF08 Escalabilidade**: suportar picos de acesso vindos de divulgação no
  Discord sem cair [volumetria a definir].

## 6. Regras de negócio (propostas, a validar)
- **RN01 Acesso à apresentação** — categoria: captação. Apresentação e
  flashes são públicos; desenho completo é só de assinante ativo.
  Implementada por RF01, RF02, RF09.
- **RN02 Conta só após pagamento** — categoria: venda. A conta de assinante
  só é criada após validação dos dados e aprovação do pagamento.
  Implementada por RF06, RF07.
- **RN03 Um e-mail, uma conta** — categoria: conta. E-mail já cadastrado não
  cria conta duplicada; o sistema orienta entrar ou recuperar acesso.
  Implementada por RF04, RF07.
- **RN04 Vigência da assinatura** — categoria: assinatura. O acesso vale
  pelo período pago [periodicidade a definir]; vencido sem renovação, volta
  a ser visitante. Implementada por RF09, RF11, RF12.
- **RN05 Renovação** — categoria: assinatura. [A definir: automática no
  cartão ou manual por link; aviso prévio de cobrança.]
- **RN06 Inadimplência** — categoria: assinatura. Pagamento recusado na
  renovação gera aviso e prazo de regularização [a definir] antes do corte.
- **RN07 Cancelamento** — categoria: assinatura. Cancelar interrompe
  renovações futuras e mantém acesso até o fim do período pago [a confirmar].
- **RN08 Divulgação só para ativos** — categoria: comunicação. Divulgações
  de conteúdo pago vão apenas a assinantes ativos; ex-assinante só recebe
  se autorizar. Implementada por RF10.
- **RN09 Reembolso** — categoria: venda. [A definir: prazo e condições,
  respeitando o direito de arrependimento do consumidor.]
- **RN10 Vínculo com o Discord** — categoria: conta. [A definir: conta
  vinculada ao usuário do Discord e/ou cargo de assinante na comunidade.]

## 7. Fluxo principal
1. Visitante clica no endereço no Discord. 2. Assiste à apresentação com
flashes. 3. Aciona o link de compra e escolhe o plano. 4. Informa dados e
pagamento. 5. Sistema valida; aprovado, cria a conta. 6. Assinante recebe
confirmação e acessa os desenhos completos. 7. Passa a receber divulgações.

## 8. Fluxos alternativos e exceções
- Pagamento recusado: mensagem clara, permitir trocar meio de pagamento sem
  perder os dados já informados.
- Pagamento pendente (ex.: boleto/Pix aguardando): conta só ativa após
  confirmação; avisar o comprador do estado.
- E-mail já cadastrado: orientar login/recuperação (RN03).
- Abandono do checkout: não criar conta nem cobrar; [a definir: lembrete].

## 9. Critérios de aceite (exemplos)
- Dado visitante sem conta, quando abrir o endereço, então vê apresentação e
  flashes e não acessa desenho completo.
- Dado pagamento aprovado, quando a validação concluir, então a conta existe,
  a confirmação foi enviada e o acesso completo está liberado.
- Dado pagamento recusado, então nenhuma conta de assinante é criada e o
  comprador sabe o motivo e como tentar de novo.
- Dado assinatura vencida sem renovação, então o acesso completo é bloqueado
  e as divulgações param.

## 10. Rastreabilidade
HU01–HU02 → RF01–RF02, RN01 · HU03–HU05 → RF03–RF08, RN02–RN03 ·
HU06–HU08 → RF09–RF12, RN04–RN08 · HU09 → RF13, RN01/RN08.

## 11. Pendências para o Michel definir
Nome do animê; planos, preços e periodicidade; meios de pagamento e gateway;
dados coletados no checkout; canal das divulgações; renovação automática ou
manual; prazo de inadimplência; reembolso; vínculo/cargo no Discord;
legendas e volumetria esperada.

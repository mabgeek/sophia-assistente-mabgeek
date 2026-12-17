# Cards Trello — novas seções da página (front-end 0.8.17)

Quadro: **MAB GEEK — Desenvolvimento**. Criar sem duplicar: buscar pelo título
exato antes; se já existir, atualizar o cartão existente em vez de criar outro.
Lista sugerida: **PRONTO PARA TESTE** após deploy no DEV; antes disso,
**EM DESENVOLVIMENTO**. Etiqueta: UX/UI quando existir.

| Título do cartão | Escopo / critério de aceite |
|---|---|
| `[Front-end] Seção Transforme seu servidor em um lugar fantástico` | Título e subtítulo originais da Sophia; visual igual ao protótipo aprovado; desktop/mobile sem corte. |
| `[Front-end] Seção Diversão que mantém a galera por perto` | Texto original, arte própria da Sophia, chips `/ship` `/enquete` `/sorteio` `/perfil` clicando e buscando o comando. |
| `[Front-end] Seção Conversar rende experiência e cargos (XP)` | Texto original, chips `/nivel` `/ranking` `/cargo` e XP em call funcionais; sem prometer back-end não entregue. |
| `[Front-end] Seção Alertas para quem cria conteúdo` | Texto original, chips YouTube/Twitch/Bluesky/`/noticia` funcionais; alertas reais dependem do contrato do back-end. |
| `[Front-end] Seção Do seu jeito, em cada servidor (customização)` | Texto original, chips Boas-vindas/Cargos por reação/Painel de controle funcionais. |
| `[Front-end] Seção Uma comunidade com a sua cara` | Texto original, chips `/evento`/Aniversários/Sugestões/Jornal MAB funcionais. |
| `[Front-end] Botões e chips das novas seções funcionando` | Nenhum botão sem handler; regressão em `frontend/tests/buttons.test.mjs`; validar clicando no DEV com print. |
| `[Front-end] i18n PT-BR/EN/ES das novas seções` | Toda chave `data-i18n*` nova existe em EN e ES; trocar idioma traduz a página inteira. |
| `[Front-end] Deploy DEV 0.8.17 + validação visual com print` | Paulo publica front 0.8.17 no DEV e posta run + smoke com rodapé v0.8.17; validar desktop/mobile, botões, idiomas e Tema antes de liberar. |

Regra de conteúdo: inspiração apenas estrutural; nenhum texto, arte, personagem
ou marca de terceiros. Identidade, mascote e textos são originais da Sophia.

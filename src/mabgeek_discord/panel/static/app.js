"use strict";
/* Painel de administração da Sophia — front-end simples, sem build.
   Tipos espelhados em frontend/src/index.ts (PanelGuild, GuildConfig...).
   Nenhum segredo aqui: sessão é cookie HttpOnly e mutações levam CSRF. */

const $ = (id) => document.getElementById(id);
let csrfToken = "";
let inviteUrl = "";
let servidorAtual = null;
let canaisReacao = [];
let cargosReacao = [];
let painelEditando = null;
let configAtual = null;

function mostrarErro(mensagem) {
  const el = $("erro");
  el.textContent = mensagem || "";
  el.hidden = !mensagem;
}

async function api(caminho, opcoes = {}) {
  const resposta = await fetch(caminho, {
    headers: { "Content-Type": "application/json", ...(opcoes.headers || {}) },
    ...opcoes,
  });
  const dados = await resposta.json().catch(() => ({}));
  if (!resposta.ok) {
    throw new Error(dados.error || `Erro ${resposta.status}. Tente de novo.`);
  }
  return dados;
}

function mostrarTela(id) {
  for (const tela of ["tela-login", "tela-servidores", "tela-config"]) {
    $(tela).hidden = tela !== id;
  }
}

async function iniciar() {
  mostrarErro("");
  let me;
  try {
    me = await api("/api/me");
  } catch {
    mostrarTela("tela-login");
    return;
  }
  csrfToken = me.csrf_token;
  inviteUrl = me.invite_url;
  $("convite").href = inviteUrl;
  $("usuario").hidden = false;
  $("usuario-nome").textContent =
    `${me.user.display_name} (@${me.user.username})`;
  if (me.user.avatar_url) {
    $("usuario-avatar").src = me.user.avatar_url;
    $("usuario-avatar").hidden = false;
  }
  await listarServidores();
}

async function listarServidores() {
  mostrarTela("tela-servidores");
  const { guilds } = await api("/api/guilds");
  const lista = $("lista-servidores");
  lista.textContent = "";
  $("sem-servidores").hidden = guilds.length > 0;
  for (const guild of guilds) {
    lista.appendChild(cartaoServidor(guild));
  }
}

function cartaoServidor(guild) {
  const cartao = document.createElement("article");
  cartao.className = "cartao servidor";
  const cabecalho = document.createElement("div");
  cabecalho.className = "cabecalho";
  if (guild.icon_url) {
    const img = document.createElement("img");
    img.src = guild.icon_url;
    img.alt = "";
    cabecalho.appendChild(img);
  } else {
    const sem = document.createElement("div");
    sem.className = "sem-icone";
    sem.textContent = (guild.name || "?").slice(0, 1).toUpperCase();
    cabecalho.appendChild(sem);
  }
  const titulo = document.createElement("h2");
  titulo.textContent = guild.name;
  cabecalho.appendChild(titulo);
  cartao.appendChild(cabecalho);

  const selo = document.createElement("span");
  if (guild.sophia_present) {
    selo.className = "selo";
    selo.textContent = `🟢 Sophia presente · prefixo "${guild.config.prefix}"`;
    cartao.appendChild(selo);
    const botao = document.createElement("button");
    botao.className = "botao primario";
    botao.textContent = "Configurar";
    botao.addEventListener("click", () => abrirConfig(guild));
    cartao.appendChild(botao);
  } else {
    selo.className = "selo ausente";
    selo.textContent = "⚪ Sophia ainda não está neste servidor";
    cartao.appendChild(selo);
    const link = document.createElement("a");
    link.className = "botao primario";
    link.href = inviteUrl;
    link.target = "_blank";
    link.rel = "noopener";
    link.textContent = "Adicionar a Sophia";
    cartao.appendChild(link);
  }
  return cartao;
}

async function abrirConfig(guild) {
  mostrarErro("");
  const dados = await api(`/api/guilds/${guild.id}`);
  servidorAtual = guild;
  mostrarTela("tela-config");
  $("config-titulo").textContent = `Configuração — ${guild.name}`;
  $("presenca").textContent = dados.presence;
  const cfg = dados.config;
  $("cfg-prefix").value = cfg.prefix;
  $("cfg-mention-message").value = cfg.mention_message || "";
  $("cfg-commands").checked = cfg.commands_enabled;
  $("cfg-mention").checked = cfg.mention_reply_enabled;
  $("cfg-button-roles").checked = cfg.button_roles_enabled;
  $("cfg-reaction-roles").checked = cfg.reaction_roles_enabled !== false;
  configAtual = cfg;
  $("config-status").textContent = "";
  $("botoes-status").textContent = "";
  desenharBotoes(dados.button_role_bindings);
  await carregarReacoes(dados.reaction_role_panels || []);
}

function linhaBotao(binding = { slug: "", role_id: "", label: "" }) {
  const linha = document.createElement("div");
  linha.className = "linha-botao";
  linha.innerHTML = `
    <label>Slug do botão
      <input class="b-slug" placeholder="gamer" maxlength="64"></label>
    <label>ID do cargo
      <input class="b-role" inputmode="numeric" placeholder="123456789012345678"></label>
    <label>Rótulo (opcional)
      <input class="b-label" maxlength="80" placeholder="Cargo Gamer"></label>`;
  linha.querySelector(".b-slug").value = binding.slug;
  linha.querySelector(".b-role").value = binding.role_id;
  linha.querySelector(".b-label").value = binding.label;
  const remover = document.createElement("button");
  remover.type = "button";
  remover.className = "botao secundario";
  remover.textContent = "Remover";
  remover.addEventListener("click", () => linha.remove());
  linha.appendChild(remover);
  return linha;
}

function desenharBotoes(bindings) {
  const lista = $("lista-botoes");
  lista.textContent = "";
  for (const binding of bindings) lista.appendChild(linhaBotao(binding));
  if (!bindings.length) lista.appendChild(linhaBotao());
}

$("adicionar-botao").addEventListener("click", () => {
  $("lista-botoes").appendChild(linhaBotao());
});

$("form-config").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const status = $("config-status");
  try {
    await api(`/api/guilds/${servidorAtual.id}/config`, {
      method: "PUT",
      headers: { "X-CSRF-Token": csrfToken },
      body: JSON.stringify({
        prefix: $("cfg-prefix").value,
        mention_message: $("cfg-mention-message").value,
        commands_enabled: $("cfg-commands").checked,
        mention_reply_enabled: $("cfg-mention").checked,
        button_roles_enabled: $("cfg-button-roles").checked,
        reaction_roles_enabled: $("cfg-reaction-roles").checked,
      }),
    });
    status.textContent = "✅ Salvo! Vale já para o bot online.";
    status.className = "ok";
  } catch (erro) {
    status.textContent = erro.message;
    status.className = "erro";
  }
});

$("form-botoes").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const status = $("botoes-status");
  const bindings = [...document.querySelectorAll(".linha-botao")]
    .map((linha) => ({
      slug: linha.querySelector(".b-slug").value.trim(),
      role_id: linha.querySelector(".b-role").value.trim(),
      label: linha.querySelector(".b-label").value.trim(),
    }))
    .filter((b) => b.slug || b.role_id);
  try {
    const dados = await api(`/api/guilds/${servidorAtual.id}/button-roles`, {
      method: "PUT",
      headers: { "X-CSRF-Token": csrfToken },
      body: JSON.stringify({ bindings }),
    });
    desenharBotoes(dados.button_role_bindings);
    status.textContent = "✅ Botões salvos!";
    status.className = "ok";
  } catch (erro) {
    status.textContent = erro.message;
    status.className = "erro";
  }
});


/* --- Cargos por reação (estilo Carl-bot) ---------------------------------- */

async function carregarReacoes(paineis) {
  const [canais, cargos] = await Promise.all([
    api(`/api/guilds/${servidorAtual.id}/channels`),
    api(`/api/guilds/${servidorAtual.id}/roles`),
  ]);
  canaisReacao = canais.channels;
  cargosReacao = cargos.roles;
  const select = $("rr-canal");
  select.textContent = "";
  for (const canal of canaisReacao) {
    const opcao = document.createElement("option");
    opcao.value = canal.id;
    opcao.textContent = `#${canal.name}`;
    select.appendChild(opcao);
  }
  desenharPaineisReacao(paineis);
  limparFormularioReacoes();
  preencherEventos();
}

function nomeCanal(id) {
  const canal = canaisReacao.find((c) => c.id === id);
  return canal ? `#${canal.name}` : `canal ${id}`;
}

function desenharPaineisReacao(paineis) {
  const lista = $("lista-paineis-reacao");
  lista.textContent = "";
  if (!paineis.length) {
    const aviso = document.createElement("p");
    aviso.className = "aviso";
    aviso.textContent = "Nenhum painel ainda. Crie o primeiro abaixo.";
    lista.appendChild(aviso);
    return;
  }
  for (const painel of paineis) {
    const cartao = document.createElement("article");
    cartao.className = "painel-reacao";
    const texto = document.createElement("div");
    const titulo = document.createElement("strong");
    titulo.textContent = painel.title;
    const detalhe = document.createElement("p");
    const pares = painel.pairs
      .map((par) => `${par.emoji} ${par.label || par.role_id}`)
      .join(" · ");
    detalhe.textContent =
      `${nomeCanal(painel.channel_id)} · modo ${painel.mode} · ` +
      (painel.message_id ? `mensagem ${painel.message_id}` : "não publicado") +
      ` — ${pares}`;
    texto.append(titulo, detalhe);
    cartao.appendChild(texto);
    for (const [rotulo, acao] of [
      ["Publicar", () => publicarPainel(painel)],
      ["Editar", () => editarPainel(painel)],
      ["Excluir", () => excluirPainel(painel)],
    ]) {
      const botao = document.createElement("button");
      botao.type = "button";
      botao.className = "botao secundario";
      botao.textContent = rotulo;
      botao.addEventListener("click", () =>
        acao().catch((erro) => mostrarErro(erro.message)));
      cartao.appendChild(botao);
    }
    lista.appendChild(cartao);
  }
}

function linhaPar(par = { emoji: "", role_id: "", label: "" }) {
  const linha = document.createElement("div");
  linha.className = "linha-par";
  linha.innerHTML = `
    <label>Emoji
      <input class="rr-emoji" placeholder="🎮 ou <:nome:id>"></label>
    <label>Cargo
      <select class="rr-role"></select></label>
    <label>Rótulo (opcional)
      <input class="rr-label" maxlength="80" placeholder="Cargo Gamer"></label>`;
  const select = linha.querySelector(".rr-role");
  for (const cargo of cargosReacao) {
    const opcao = document.createElement("option");
    opcao.value = cargo.id;
    opcao.textContent = cargo.name;
    select.appendChild(opcao);
  }
  linha.querySelector(".rr-emoji").value = par.emoji;
  if (par.role_id) select.value = par.role_id;
  linha.querySelector(".rr-label").value = par.label || "";
  const remover = document.createElement("button");
  remover.type = "button";
  remover.className = "botao secundario";
  remover.textContent = "Remover";
  remover.addEventListener("click", () => linha.remove());
  linha.appendChild(remover);
  return linha;
}

function desenharPares(pares) {
  const lista = $("lista-pares-reacao");
  lista.textContent = "";
  for (const par of pares) lista.appendChild(linhaPar(par));
  if (!pares.length) lista.appendChild(linhaPar());
}

function limparFormularioReacoes() {
  painelEditando = null;
  $("reacoes-titulo-form").textContent = "Novo painel";
  $("rr-titulo").value = "Cargos por reação";
  $("rr-descricao").value = "";
  $("rr-modo").value = "normal";
  $("rr-mensagem").value = "";
  $("rr-cancelar").hidden = true;
  $("reacoes-status").textContent = "";
  desenharPares([]);
}

function editarPainel(painel) {
  painelEditando = painel.id;
  $("reacoes-titulo-form").textContent = `Editar painel — ${painel.title}`;
  $("rr-canal").value = painel.channel_id;
  $("rr-titulo").value = painel.title;
  $("rr-descricao").value = painel.description || "";
  $("rr-modo").value = painel.mode;
  $("rr-mensagem").value = painel.message_id || "";
  $("rr-cancelar").hidden = false;
  desenharPares(painel.pairs);
  $("form-reacoes").scrollIntoView({ behavior: "smooth" });
}

async function recarregarPaineis() {
  const dados = await api(`/api/guilds/${servidorAtual.id}/reaction-roles`);
  desenharPaineisReacao(dados.reaction_role_panels);
}

async function publicarPainel(painel) {
  const status = $("reacoes-status");
  await api(
    `/api/guilds/${servidorAtual.id}/reaction-roles/${painel.id}/publish`,
    { method: "POST", headers: { "X-CSRF-Token": csrfToken }, body: "{}" });
  status.textContent = "✅ Publicado! Reações adicionadas na mensagem.";
  status.className = "ok";
  await recarregarPaineis();
}

async function excluirPainel(painel) {
  if (!confirm(`Excluir o painel "${painel.title}"? A mensagem no Discord fica.`)) {
    return;
  }
  await api(`/api/guilds/${servidorAtual.id}/reaction-roles/${painel.id}`, {
    method: "DELETE",
    headers: { "X-CSRF-Token": csrfToken },
  });
  if (painelEditando === painel.id) limparFormularioReacoes();
  await recarregarPaineis();
}

$("adicionar-par").addEventListener("click", () => {
  $("lista-pares-reacao").appendChild(linhaPar());
});
$("rr-cancelar").addEventListener("click", limparFormularioReacoes);

$("form-reacoes").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const status = $("reacoes-status");
  const pairs = [...document.querySelectorAll(".linha-par")]
    .map((linha) => ({
      emoji: linha.querySelector(".rr-emoji").value.trim(),
      role_id: linha.querySelector(".rr-role").value,
      label: linha.querySelector(".rr-label").value.trim(),
    }))
    .filter((par) => par.emoji);
  const corpo = {
    channel_id: $("rr-canal").value,
    message_id: $("rr-mensagem").value.trim() || null,
    title: $("rr-titulo").value.trim(),
    description: $("rr-descricao").value.trim(),
    mode: $("rr-modo").value,
    pairs,
  };
  try {
    const caminho = painelEditando
      ? `/api/guilds/${servidorAtual.id}/reaction-roles/${painelEditando}`
      : `/api/guilds/${servidorAtual.id}/reaction-roles`;
    await api(caminho, {
      method: painelEditando ? "PUT" : "POST",
      headers: { "X-CSRF-Token": csrfToken },
      body: JSON.stringify(corpo),
    });
    status.textContent =
      "✅ Painel salvo! Clique em Publicar para postar/adicionar as reações.";
    status.className = "ok";
    limparFormularioReacoes();
    $("reacoes-status").textContent =
      "✅ Painel salvo! Clique em Publicar para postar/adicionar as reações.";
    await recarregarPaineis();
  } catch (erro) {
    status.textContent = erro.message;
    status.className = "erro";
  }
});

$("voltar").addEventListener("click", () => listarServidores().catch((e) => mostrarErro(e.message)));
$("sair").addEventListener("click", async () => {
  await api("/auth/logout", {
    method: "POST",
    headers: { "X-CSRF-Token": csrfToken },
  }).catch(() => {});
  location.reload();
});

iniciar().catch((erro) => mostrarErro(erro.message));

/* --- Boas-vindas e despedida (canal de cada embed) ------------------------ */

function corParaHex(cor) {
  return "#" + Number(cor || 0).toString(16).padStart(6, "0");
}

function preencherCanaisEvento(select, canalAtual) {
  select.textContent = "";
  const nenhum = document.createElement("option");
  nenhum.value = "";
  nenhum.textContent = "— nenhum canal (não postar) —";
  select.appendChild(nenhum);
  for (const canal of canaisReacao) {
    const opcao = document.createElement("option");
    opcao.value = canal.id;
    opcao.textContent = `#${canal.name}`;
    select.appendChild(opcao);
  }
  select.value = canalAtual ? String(canalAtual) : "";
}

function preencherEventos() {
  if (!configAtual) return;
  const cfg = configAtual;
  $("ev-welcome-enabled").checked = cfg.welcome_enabled;
  preencherCanaisEvento($("ev-welcome-channel"), cfg.welcome_channel_id);
  $("ev-welcome-title").value = cfg.welcome_title || "";
  $("ev-welcome-description").value = cfg.welcome_description || "";
  $("ev-welcome-color").value = corParaHex(cfg.welcome_color);
  $("ev-welcome-image").value = cfg.welcome_image_url || "";
  $("ev-farewell-enabled").checked = cfg.farewell_enabled;
  preencherCanaisEvento($("ev-farewell-channel"), cfg.farewell_channel_id);
  $("ev-farewell-title").value = cfg.farewell_title || "";
  $("ev-farewell-description").value = cfg.farewell_description || "";
  $("ev-farewell-color").value = corParaHex(cfg.farewell_color);
  $("ev-farewell-image").value = cfg.farewell_image_url || "";
  $("eventos-status").textContent = "";
}

$("form-eventos").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const status = $("eventos-status");
  try {
    const dados = await api(`/api/guilds/${servidorAtual.id}/config`, {
      method: "PUT",
      headers: { "X-CSRF-Token": csrfToken },
      body: JSON.stringify({
        welcome_enabled: $("ev-welcome-enabled").checked,
        welcome_channel_id: $("ev-welcome-channel").value || null,
        welcome_title: $("ev-welcome-title").value,
        welcome_description: $("ev-welcome-description").value,
        welcome_color: $("ev-welcome-color").value,
        welcome_image_url: $("ev-welcome-image").value.trim(),
        farewell_enabled: $("ev-farewell-enabled").checked,
        farewell_channel_id: $("ev-farewell-channel").value || null,
        farewell_title: $("ev-farewell-title").value,
        farewell_description: $("ev-farewell-description").value,
        farewell_color: $("ev-farewell-color").value,
        farewell_image_url: $("ev-farewell-image").value.trim(),
      }),
    });
    configAtual = dados.config;
    preencherEventos();
    status.textContent = "✅ Salvo! Vale já para o bot online.";
    status.className = "ok";
  } catch (erro) {
    status.textContent = erro.message;
    status.className = "erro";
  }
});

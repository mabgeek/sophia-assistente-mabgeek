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
  for (const tela of ["tela-login", "tela-servidores", "tela-config", "tela-admin"]) {
    $(tela).hidden = tela !== id;
  }
}

async function iniciar() {
  mostrarErro("");
  let me;
  try {
    me = await api("/api/me");
  } catch {
    $("visoes").hidden = false;
    mostrarTela("tela-login");
    return;
  }
  csrfToken = me.csrf_token;
  $("visoes").hidden = false;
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


function cartaoStatus(titulo, linhas) {
  const cartao = document.createElement("article");
  cartao.className = "cartao servidor";
  const h = document.createElement("h2");
  h.textContent = titulo;
  cartao.appendChild(h);
  for (const linha of linhas) {
    const p = document.createElement("p");
    p.textContent = linha;
    cartao.appendChild(p);
  }
  return cartao;
}

function linhaEvento(evento) {
  const p = document.createElement("p");
  const quando = evento.occurred_at
    ? new Date(evento.occurred_at).toLocaleString("pt-BR") : "";
  const quem = evento.actor_name || evento.actor_id || "sistema";
  const servidor = evento.guild_id ? ` · servidor ${evento.guild_id}` : "";
  p.textContent = `${quando} — ${evento.action} — ${quem}${servidor}`;
  return p;
}

async function desenharEventos(eventos) {
  const lista = $("admin-eventos");
  lista.textContent = "";
  if (!eventos.length) {
    lista.textContent = "Nenhum evento registrado ainda.";
    return;
  }
  for (const evento of eventos) lista.appendChild(linhaEvento(evento));
}

let adminCsrf = "";
let adminPermissoes = [];

async function abrirAdmin() {
  mostrarErro("");
  mostrarTela("tela-admin");
  let quem;
  try {
    quem = await api("/api/admin/me");
  } catch {
    $("form-admin-login").hidden = false;
    $("admin-quem").hidden = true;
    return;
  }
  $("form-admin-login").hidden = true;
  adminCsrf = quem.csrf_token;
  adminPermissoes = quem.permissions || [];
  $("admin-quem").hidden = false;
  $("admin-quem").textContent =
    `Logado como ${quem.username} · perfil ${quem.profile} · permissões: ${adminPermissoes.join(", ")}`;
  const podeGerenciar = adminPermissoes.includes("users.manage");
  for (const secao of ["admin-usuarios-secao", "admin-perfis-secao",
                       "admin-permissoes-secao", "admin-funcionalidades-secao",
                       "admin-empresas-secao"]) {
    $(secao).hidden = !podeGerenciar;
  }
  $("admin-eventos-secao").hidden = !adminPermissoes.includes("events.view");
  if (podeGerenciar) { await carregarCrudAdmin(); await carregarEmpresasTokens(); }
  if (!adminPermissoes.includes("dashboard.view")) {
    $("admin-status").textContent = "";
    $("admin-servidores").textContent = "";
    if (adminPermissoes.includes("events.view")) {
      const { events } = await api("/api/admin/events?limit=100");
      await desenharEventos(events);
    }
    return;
  }
  const dados = await api("/api/admin/overview");
  const status = $("admin-status");
  status.textContent = "";
  const painel = dados.services.panel;
  const bot = dados.services.bot;
  const storage = dados.services.storage;
  status.appendChild(cartaoStatus("Painel", [
    painel.up ? "🟢 No ar" : "🔴 Fora do ar",
    `Tempo no ar: ${Math.round(painel.uptime_seconds || 0)}s`,
    `Requisições: ${painel.requests_total || 0} · erros 5xx: ${painel.errors_5xx_total || 0}`,
  ]));
  status.appendChild(cartaoStatus("Bot (sonda REST)", [
    bot.reachable ? "🟢 Discord respondeu" : "🔴 Sem resposta do Discord",
    `Servidores com a Sophia: ${bot.guilds_total}`,
    `Presença configurada: ${bot.presence}`,
    ...(bot.error ? [bot.error] : []),
  ]));
  status.appendChild(cartaoStatus("Bancos / persistência", [
    `Backend: ${storage.storage_backend}`,
    `MongoDB configurado: ${storage.mongodb_configured ? "sim" : "não"}`,
    `Relacional configurado: ${storage.database_configured ? "sim" : "não"}`,
  ]));
  status.appendChild(cartaoStatus("Totais", [
    `Configurações de servidor: ${dados.totals.guild_configs}`,
    `Painéis de cargos por reação: ${dados.totals.reaction_role_panels}`,
    `Botões de cargo: ${dados.totals.button_role_bindings}`,
    `Eventos registrados: ${dados.totals.audit_events}`,
  ]));
  const servidores = $("admin-servidores");
  servidores.textContent = "";
  for (const guild of dados.guilds) {
    const p = document.createElement("p");
    const cfg = guild.config;
    p.textContent =
      `${guild.sophia_present ? "🟢" : "⚪"} ${guild.name || guild.id} (${guild.id})` +
      (cfg ? ` · prefixo "${cfg.prefix}" · comandos ${cfg.commands_enabled ? "ligados" : "desligados"}` : " · sem configuração") +
      ` · ${guild.reaction_role_panels} painel(is) de reação · ${guild.button_role_bindings} botão(ões)`;
    servidores.appendChild(p);
  }
  await desenharEventos(dados.recent_events);
}

$("visao-publica").addEventListener("click", () =>
  listarServidores().catch((erro) => mostrarErro(erro.message)));
$("visao-admin").addEventListener("click", () =>
  abrirAdmin().catch((erro) => mostrarErro(erro.message)));
$("admin-atualizar").addEventListener("click", () =>
  abrirAdmin().catch((erro) => mostrarErro(erro.message)));
$("admin-filtrar").addEventListener("click", async () => {
  try {
    const acao = $("admin-filtro-acao").value.trim();
    const query = acao ? `?limit=100&action=${encodeURIComponent(acao)}` : "?limit=100";
    const { events } = await api(`/api/admin/events${query}`);
    await desenharEventos(events);
  } catch (erro) {
    mostrarErro(erro.message);
  }
});


/* --- CRUD da administração: usuários, perfis, permissões, funcionalidades - */

let crudAdmin = { users: [], profiles: [], permissions: [], features: [] };
const editandoAdmin = { users: null, profiles: null, permissions: null, features: null };

function cabecalhosAdmin() {
  return { "X-CSRF-Token": adminCsrf || csrfToken };
}

async function carregarCrudAdmin() {
  const [usuarios, perfis, permissoes, funcionalidades] = await Promise.all([
    api("/api/admin/users"), api("/api/admin/profiles"),
    api("/api/admin/permissions"), api("/api/admin/features"),
  ]);
  crudAdmin = { users: usuarios.users, profiles: perfis.profiles,
                permissions: permissoes.permissions,
                features: funcionalidades.features };
  desenharUsuariosAdmin();
  desenharRbacAdmin("profiles");
  desenharRbacAdmin("permissions");
  desenharRbacAdmin("features");
  preencherSelectPerfis();
  preencherChecksAdmin();
}

function linhaCrudAdmin(texto, editar, excluir) {
  const linha = document.createElement("div");
  linha.className = "painel-reacao";
  const p = document.createElement("p");
  p.textContent = texto;
  linha.appendChild(p);
  for (const [rotulo, acao] of [["Editar", editar], ["Excluir", excluir]]) {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "botao secundario";
    botao.textContent = rotulo;
    botao.addEventListener("click", () =>
      Promise.resolve(acao()).catch((erro) => mostrarErro(erro.message)));
    linha.appendChild(botao);
  }
  return linha;
}

function desenharUsuariosAdmin() {
  const lista = $("admin-usuarios");
  lista.textContent = "";
  if (!crudAdmin.users.length) lista.textContent = "Nenhum usuário ainda.";
  for (const user of crudAdmin.users) {
    lista.appendChild(linhaCrudAdmin(
      `${user.username} · perfil ${user.profile}` +
      `${user.disabled ? " · desativado" : ""} · permissões: ${(user.permissions || []).join(", ")}`,
      () => editarUsuarioAdmin(user),
      async () => {
        if (!confirm(`Excluir o usuário "${user.username}"?`)) return;
        await api(`/api/admin/users/${encodeURIComponent(user.username)}`,
          { method: "DELETE", headers: cabecalhosAdmin() });
        if (editandoAdmin.users === user.username) limparFormUsuarioAdmin();
        await carregarCrudAdmin();
      }));
  }
}

function preencherSelectPerfis() {
  const select = $("novo-admin-perfil");
  const atual = select.value;
  select.textContent = "";
  for (const perfil of crudAdmin.profiles) {
    const opcao = document.createElement("option");
    opcao.value = perfil.id;
    opcao.textContent = `${perfil.id} — ${perfil.name}${perfil.active ? "" : " (inativo)"}`;
    select.appendChild(opcao);
  }
  if (atual) select.value = atual;
}

function editarUsuarioAdmin(user) {
  editandoAdmin.users = user.username;
  $("admin-usuario-titulo-form").textContent = `Editar usuário — ${user.username}`;
  $("novo-admin-usuario").value = user.username;
  $("novo-admin-usuario").disabled = true;
  $("novo-admin-senha").value = "";
  $("novo-admin-senha").required = false;
  $("novo-admin-perfil").value = user.profile;
  $("novo-admin-desativado").checked = Boolean(user.disabled);
  $("admin-usuario-salvar").textContent = "Salvar usuário";
  $("admin-usuario-cancelar").hidden = false;
  $("form-admin-usuario").scrollIntoView({ behavior: "smooth" });
}

function limparFormUsuarioAdmin() {
  editandoAdmin.users = null;
  $("admin-usuario-titulo-form").textContent = "Novo usuário";
  $("novo-admin-usuario").value = "";
  $("novo-admin-usuario").disabled = false;
  $("novo-admin-senha").value = "";
  $("novo-admin-senha").required = true;
  $("novo-admin-desativado").checked = false;
  $("admin-usuario-salvar").textContent = "Criar usuário";
  $("admin-usuario-cancelar").hidden = true;
}

$("admin-usuario-cancelar").addEventListener("click", limparFormUsuarioAdmin);

const RBAC_ADMIN = {
  profiles: { lista: "admin-perfis", prefixo: "perfil", rotulo: "perfil",
              vinculos: "permission_ids", vinculoRotulo: "permissões" },
  permissions: { lista: "admin-permissoes", prefixo: "permissao",
                 rotulo: "permissão", vinculos: "feature_ids",
                 vinculoRotulo: "funcionalidades" },
  features: { lista: "admin-funcionalidades", prefixo: "funcionalidade",
              rotulo: "funcionalidade", vinculos: null, vinculoRotulo: "" },
};

function desenharRbacAdmin(kind) {
  const cfg = RBAC_ADMIN[kind];
  const lista = $(cfg.lista);
  lista.textContent = "";
  if (!crudAdmin[kind].length) lista.textContent = "Nenhum cadastro ainda.";
  for (const item of crudAdmin[kind]) {
    const vinculos = cfg.vinculos
      ? ` · ${cfg.vinculoRotulo}: ${(item[cfg.vinculos] || []).join(", ") || "nenhuma"}` : "";
    lista.appendChild(linhaCrudAdmin(
      `${item.id} — ${item.name}${item.active ? "" : " · inativo"}${vinculos}` +
      (item.description ? ` · ${item.description}` : ""),
      () => editarRbacAdmin(kind, item),
      async () => {
        if (!confirm(`Excluir ${cfg.rotulo} "${item.id}"?`)) return;
        await api(`/api/admin/${kind}/${encodeURIComponent(item.id)}`,
          { method: "DELETE", headers: cabecalhosAdmin() });
        if (editandoAdmin[kind] === item.id) limparFormRbacAdmin(kind);
        await carregarCrudAdmin();
      }));
  }
}

function checksAdmin(containerId, itens, selecionados) {
  const caixa = $(containerId);
  caixa.textContent = "";
  for (const item of itens) {
    const rotulo = document.createElement("label");
    rotulo.className = "check";
    const check = document.createElement("input");
    check.type = "checkbox";
    check.value = item.id;
    check.checked = selecionados.includes(item.id);
    rotulo.append(check, ` ${item.id} — ${item.name}`);
    caixa.appendChild(rotulo);
  }
}

function preencherChecksAdmin() {
  const perfil = crudAdmin.profiles.find((x) => x.id === editandoAdmin.profiles);
  const permissao = crudAdmin.permissions.find(
    (x) => x.id === editandoAdmin.permissions);
  checksAdmin("perfil-permissoes", crudAdmin.permissions,
              perfil ? perfil.permission_ids : []);
  checksAdmin("permissao-funcionalidades", crudAdmin.features,
              permissao ? permissao.feature_ids : []);
}

function marcadosAdmin(containerId) {
  return [...$(containerId).querySelectorAll("input:checked")]
    .map((check) => check.value);
}

function editarRbacAdmin(kind, item) {
  const cfg = RBAC_ADMIN[kind];
  editandoAdmin[kind] = item.id;
  $(`admin-${cfg.prefixo}-titulo-form`).textContent =
    `Editar ${cfg.rotulo} — ${item.id}`;
  $(`${cfg.prefixo}-id`).value = item.id;
  $(`${cfg.prefixo}-id`).disabled = true;
  $(`${cfg.prefixo}-nome`).value = item.name;
  $(`${cfg.prefixo}-descricao`).value = item.description || "";
  $(`${cfg.prefixo}-ativo`).checked = Boolean(item.active);
  $(`admin-${cfg.prefixo}-cancelar`).hidden = false;
  preencherChecksAdmin();
  $(`form-admin-${cfg.prefixo}`).scrollIntoView({ behavior: "smooth" });
}

function limparFormRbacAdmin(kind) {
  const cfg = RBAC_ADMIN[kind];
  editandoAdmin[kind] = null;
  $(`admin-${cfg.prefixo}-titulo-form`).textContent =
    kind === "features" ? "Nova funcionalidade"
      : kind === "permissions" ? "Nova permissão" : "Novo perfil";
  for (const campo of ["id", "nome", "descricao"]) {
    $(`${cfg.prefixo}-${campo}`).value = "";
  }
  $(`${cfg.prefixo}-id`).disabled = false;
  $(`${cfg.prefixo}-ativo`).checked = true;
  $(`admin-${cfg.prefixo}-cancelar`).hidden = true;
  preencherChecksAdmin();
}

for (const kind of Object.keys(RBAC_ADMIN)) {
  const cfg = RBAC_ADMIN[kind];
  $(`admin-${cfg.prefixo}-cancelar`).addEventListener(
    "click", () => limparFormRbacAdmin(kind));
  $(`form-admin-${cfg.prefixo}`).addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const status = $(`admin-${cfg.prefixo}-status`);
    const corpo = {
      id: $(`${cfg.prefixo}-id`).value.trim().toLowerCase(),
      name: $(`${cfg.prefixo}-nome`).value.trim(),
      description: $(`${cfg.prefixo}-descricao`).value.trim(),
      active: $(`${cfg.prefixo}-ativo`).checked,
    };
    if (kind === "profiles") corpo.permission_ids = marcadosAdmin("perfil-permissoes");
    if (kind === "permissions") {
      corpo.feature_ids = marcadosAdmin("permissao-funcionalidades");
    }
    try {
      const editando = editandoAdmin[kind];
      await api(editando ? `/api/admin/${kind}/${encodeURIComponent(editando)}`
                         : `/api/admin/${kind}`, {
        method: editando ? "PUT" : "POST",
        headers: cabecalhosAdmin(),
        body: JSON.stringify(corpo),
      });
      limparFormRbacAdmin(kind);
      status.textContent = "✅ Salvo.";
      status.className = "ok";
      await carregarCrudAdmin();
    } catch (erro) {
      status.textContent = erro.message;
      status.className = "erro";
    }
  });
}


$("form-admin-login").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const status = $("admin-login-status");
  try {
    await api("/api/admin/login", {
      method: "POST",
      body: JSON.stringify({
        username: $("admin-usuario").value.trim(),
        password: $("admin-senha").value,
      }),
    });
    $("admin-senha").value = "";
    await abrirAdmin();
  } catch (erro) {
    status.textContent = erro.message;
    status.className = "erro";
  }
});

$("form-admin-usuario").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const status = $("admin-usuario-status");
  const editando = editandoAdmin.users;
  try {
    if (editando) {
      const corpo = { profile: $("novo-admin-perfil").value,
                      disabled: $("novo-admin-desativado").checked };
      if ($("novo-admin-senha").value) corpo.password = $("novo-admin-senha").value;
      await api(`/api/admin/users/${encodeURIComponent(editando)}`, {
        method: "PUT", headers: cabecalhosAdmin(), body: JSON.stringify(corpo),
      });
    } else {
      await api("/api/admin/users", {
        method: "POST", headers: cabecalhosAdmin(),
        body: JSON.stringify({
          username: $("novo-admin-usuario").value.trim(),
          password: $("novo-admin-senha").value,
          profile: $("novo-admin-perfil").value,
        }),
      });
    }
    limparFormUsuarioAdmin();
    status.textContent = "✅ Usuário salvo.";
    status.className = "ok";
    await carregarCrudAdmin();
  } catch (erro) {
    status.textContent = erro.message;
    status.className = "erro";
  }
});

/* --- Empresas/categorias/menus/tokens (validade rolante de 7 dias) --- */
async function carregarEmpresasTokens() {
  const [empresas, categorias, menus, sub, usuarios, tokens] =
    await Promise.all([
      api("/api/admin/companies"), api("/api/admin/categories"),
      api("/api/admin/menus"), api("/api/admin/subfeatures"),
      api("/api/admin/application-users"), api("/api/admin/access-tokens"),
    ]);
  $("admin-empresas-resumo").textContent =
    `${empresas.companies.length} empresa(s) · ` +
    `${categorias.categories.length} categoria(s) · ` +
    `${menus.menus.length} menu(s) · ` +
    `${sub.subfeatures.length} subfuncionalidade(s) · ` +
    `${usuarios.application_users.length} usuário(s) da aplicação`;
  const lista = $("admin-tokens");
  lista.textContent = "";
  for (const token of tokens.access_tokens) {
    const linha = document.createElement("p");
    linha.textContent =
      `${token.id} · usuário ${token.user_id} · empresa ${token.company_id}` +
      ` · expira ${token.expires_at}` +
      (token.revoked_at ? ` · revogado ${token.revoked_at}` : " · ativo");
    if (!token.revoked_at) {
      const botao = document.createElement("button");
      botao.className = "botao secundario";
      botao.textContent = "Revogar";
      botao.addEventListener("click", async () => {
        await api(`/api/admin/access-tokens/${encodeURIComponent(token.id)}`,
                  { method: "DELETE", headers: cabecalhoCsrfAdmin() });
        await carregarEmpresasTokens();
      });
      linha.appendChild(botao);
    }
    lista.appendChild(linha);
  }
}

$("form-admin-token").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  try {
    const emitido = await api("/api/admin/access-tokens", {
      method: "POST", headers: cabecalhoCsrfAdmin(),
      body: JSON.stringify({ user_id: $("token-usuario").value.trim() }),
    });
    // Texto puro só aparece agora: entregar ao cliente e não guardar.
    $("admin-token-status").textContent =
      `Token (copie agora, não será mostrado de novo): ${emitido.access_token}` +
      ` · expira em ${emitido.token.expires_at} (rola a cada uso)`;
    await carregarEmpresasTokens();
  } catch (erro) {
    mostrarErro(erro.message);
  }
});

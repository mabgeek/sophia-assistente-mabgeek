"use strict";
/* Painel de administração da Sophia — front-end simples, sem build.
   Tipos espelhados em frontend/src/index.ts (PanelGuild, GuildConfig...).
   Nenhum segredo aqui: sessão é cookie HttpOnly e mutações levam CSRF. */

const $ = (id) => document.getElementById(id);
let csrfToken = "";
let inviteUrl = "";
let servidorAtual = null;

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
  $("cfg-welcome").checked = cfg.welcome_enabled;
  $("config-status").textContent = "";
  $("botoes-status").textContent = "";
  desenharBotoes(dados.button_role_bindings);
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
        welcome_enabled: $("cfg-welcome").checked,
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

$("voltar").addEventListener("click", () => listarServidores().catch((e) => mostrarErro(e.message)));
$("sair").addEventListener("click", async () => {
  await api("/auth/logout", {
    method: "POST",
    headers: { "X-CSRF-Token": csrfToken },
  }).catch(() => {});
  location.reload();
});

iniciar().catch((erro) => mostrarErro(erro.message));

import assert from "node:assert/strict";
import test from "node:test";

import { ApiError, SophiaApi, modulePath } from "../dist/app/api.js";

function fakeResponse(status, payload) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => payload,
  };
}

test("modulePath monta a rota por guild_id", () => {
  assert.equal(modulePath("123", "comunidade"), "/api/guilds/123/modules/comunidade");
});

test("401 e 403 são somente leitura", () => {
  assert.equal(new ApiError(401, "x").readOnly, true);
  assert.equal(new ApiError(403, "x").readOnly, true);
  assert.equal(new ApiError(502, "x").readOnly, false);
});

test("bootstrap guarda o CSRF e a escrita envia X-CSRF-Token", async () => {
  const calls = [];
  const api = new SophiaApi(async (path, init) => {
    calls.push({ path, init });
    if (path === "/api/frontend/bootstrap") {
      return fakeResponse(200, { csrf_token: "token-de-teste" });
    }
    return fakeResponse(200, { state: {} });
  });
  await api.bootstrap();
  await api.saveState({ selected_guild_id: "123", current_module_id: "comunidade" });
  const write = calls[1];
  assert.equal(write.init.method, "PUT");
  assert.equal(write.init.credentials, "same-origin");
  assert.equal(write.init.headers["X-CSRF-Token"], "token-de-teste");
  assert.deepEqual(JSON.parse(write.init.body), {
    selected_guild_id: "123",
    current_module_id: "comunidade",
  });
});

test("sem CSRF da sessão, escrita é recusada sem chamar a rede", async () => {
  let called = false;
  const api = new SophiaApi(async () => {
    called = true;
    return fakeResponse(200, {});
  });
  await assert.rejects(
    () => api.updateConfig("123", { welcome_enabled: true }),
    (error) => error instanceof ApiError && error.status === 403 && error.readOnly,
  );
  assert.equal(called, false);
});

test("401 limpa o CSRF em memória", async () => {
  const api = new SophiaApi(async (path) =>
    path === "/api/frontend/bootstrap"
      ? fakeResponse(200, { csrf_token: "token-de-teste" })
      : fakeResponse(401, { error: "Sessão encerrada." }),
  );
  await api.bootstrap();
  assert.equal(api.hasCsrfToken, true);
  await assert.rejects(() => api.module("123", "conta"), ApiError);
  assert.equal(api.hasCsrfToken, false);
});

test("favoritos: salvar favorite_guild_ids com CSRF e recarregar estado", async () => {
  const calls = [];
  let saved = [];
  const api = new SophiaApi(async (path, init) => {
    calls.push({ path, init });
    if (path === "/api/frontend/bootstrap") {
      return fakeResponse(200, { csrf_token: "token-de-teste", state: { favorite_guild_ids: [] } });
    }
    if (init.method === "PUT") {
      saved = JSON.parse(init.body).favorite_guild_ids;
      return fakeResponse(200, { state: { favorite_guild_ids: saved } });
    }
    return fakeResponse(200, { state: { favorite_guild_ids: saved } });
  });
  const bootstrap = await api.bootstrap();
  assert.deepEqual(bootstrap.state.favorite_guild_ids, []);
  await api.saveState({ favorite_guild_ids: ["111", "222"] });
  const write = calls.at(-1);
  assert.equal(write.path, "/api/frontend/state");
  assert.equal(write.init.headers["X-CSRF-Token"], "token-de-teste");
  assert.deepEqual(JSON.parse(write.init.body), { favorite_guild_ids: ["111", "222"] });
  const reloaded = await api.getState();
  assert.deepEqual(reloaded.state.favorite_guild_ids, ["111", "222"]);
  await api.saveState({ favorite_guild_ids: [] });
  assert.deepEqual((await api.getState()).state.favorite_guild_ids, []);
});

test("sessões: listar, revogar uma e revoke-all com CSRF (PR nº 36)", async () => {
  const calls = [];
  const api = new SophiaApi(async (path, init) => {
    calls.push({ path, init });
    if (path === "/api/frontend/bootstrap") {
      return fakeResponse(200, { csrf_token: "token-de-teste", sessions: { active_count: 1 } });
    }
    if (path === "/api/frontend/sessions") {
      return fakeResponse(200, { active_count: 2, current: { id: "abc", current: true }, sessions: [] });
    }
    if (path.endsWith("/revoke-all")) {
      return fakeResponse(200, { ok: true, revoked: 1, kept_current: true, active: 1, current_revoked: false });
    }
    return fakeResponse(200, { ok: true, revoked: true, current: false, id: "abc" });
  });
  await api.bootstrap();
  const contract = await api.sessions();
  assert.equal(contract.active_count, 2);
  await api.revokeSession("abc");
  const result = await api.revokeAllSessions(true);
  assert.equal(result.kept_current, true);
  const del = calls.find((c) => c.init.method === "DELETE");
  assert.equal(del.path, "/api/frontend/sessions/abc");
  assert.equal(del.init.headers["X-CSRF-Token"], "token-de-teste");
  const all = calls.find((c) => c.path.endsWith("/revoke-all"));
  assert.deepEqual(JSON.parse(all.init.body), { keep_current: true });
  assert.equal(all.init.headers["X-CSRF-Token"], "token-de-teste");
});

test("sessões: 401 limpa o CSRF (sessão expirada)", async () => {
  const api = new SophiaApi(async (path) => {
    if (path === "/api/frontend/bootstrap") {
      return fakeResponse(200, { csrf_token: "token-de-teste" });
    }
    return fakeResponse(401, { error: "Sessão expirada." });
  });
  await api.bootstrap();
  await assert.rejects(() => api.sessions(), (e) => e.status === 401);
  assert.equal(api.hasCsrfToken, false);
});

test("comandos PR nº 39: GET/PUT por guild_id e DELETE reaction-roles", async () => {
  const calls = [];
  const payload = { guild_id: "123", commands_enabled: true, prefix: "!",
    disabled_commands: ["embed"],
    commands: [{ id: "embed", label: "Embed", description: "x",
      category: "Conteúdo", usage: "/embed", enabled: false }] };
  const api = new SophiaApi(async (path, init) => {
    calls.push({ path, init });
    if (path === "/api/frontend/bootstrap") return fakeResponse(200, { csrf_token: "token-de-teste" });
    return fakeResponse(200, path.includes("/commands") ? payload : { ok: true });
  });
  await api.bootstrap();
  assert.deepEqual(await api.guildCommands("123"), payload);
  assert.equal(calls.at(-1).path, "/api/guilds/123/commands");
  await api.updateGuildCommand("123", "embed", false);
  assert.equal(calls.at(-1).init.method, "PUT");
  assert.equal(calls.at(-1).init.headers["X-CSRF-Token"], "token-de-teste");
  assert.deepEqual(JSON.parse(calls.at(-1).init.body), { command: "embed", enabled: false });
  await api.updateConfig("123", { mention_channel_id: "999" });
  assert.deepEqual(JSON.parse(calls.at(-1).init.body), { mention_channel_id: "999" });
  await api.deleteReactionRolePanel("123", "painel 1");
  assert.equal(calls.at(-1).path, "/api/guilds/123/reaction-roles/painel%201");
  assert.equal(calls.at(-1).init.method, "DELETE");
});

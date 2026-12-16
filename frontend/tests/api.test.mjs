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

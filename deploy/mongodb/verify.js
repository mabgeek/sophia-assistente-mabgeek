// Sophia — verificação somente leitura do MongoDB (coleções/índices/contagens).
// Uso: mongosh "<URI do ambiente>" deploy/mongodb/verify.js
// Não imprime documento nenhum (nada de hash de senha ou dado pessoal).

const dbName =
  (typeof process !== "undefined" &&
    process.env &&
    process.env.SOPHIA_MONGODB_DATABASE) ||
  "sophia";
const sophiaDb = db.getSiblingDB(dbName);

const expected = [
  "guild_configs",
  "reaction_role_panels",
  "button_role_bindings",
  "users",
  "panel_sessions",
  "panel_states",
  "audit_events",
  "embed_templates",
  "scheduled_messages",
  "team_members",
  "admin_users",
  "profiles",
  "permissions",
  "features",
];

const existing = sophiaDb.getCollectionNames();
for (const name of expected) {
  if (!existing.includes(name)) {
    print(`FALTA coleção: ${name} (rode deploy/mongodb/init.js)`);
    continue;
  }
  const collection = sophiaDb.getCollection(name);
  const indexes = collection.getIndexes().map((index) => index.name);
  print(
    `${name}: ${collection.countDocuments({})} documento(s), ` +
      `índices: ${indexes.join(", ")}`
  );
}
print(`verificação concluída no banco "${dbName}".`);

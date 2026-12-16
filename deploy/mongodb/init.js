// Sophia — criação idempotente das coleções, validadores e índices do MongoDB.
//
// Proposta de modelo em docs/data-model.md (decisão final do MER/SGBD:
// Cléo Gomes e Michel Piroutek — https://trello.com/c/n7cjaybM).
//
// Uso (mongosh), sem nenhum segredo neste arquivo:
//   mongosh "<URI do ambiente>" deploy/mongodb/init.js
//   docker compose exec -T mongodb mongosh --quiet \
//     -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" \
//     --authenticationDatabase admin < deploy/mongodb/init.js
//
// O banco vem de SOPHIA_MONGODB_DATABASE (padrão "sophia"), igual ao app.
// Idempotente: cria a coleção se não existir, reaplica o validador via
// collMod e cria os índices (índice existente é no-op). Não apaga dados.
//
// Validadores em validationLevel "moderate": inserções e atualizações de
// documentos válidos são validadas; documento legado fora do padrão não
// trava a operação. Snowflake nas coleções que já existem é aceito como
// inteiro ou texto numérico (transição); nas coleções novas, só texto.

const dbName =
  (typeof process !== "undefined" &&
    process.env &&
    process.env.SOPHIA_MONGODB_DATABASE) ||
  "sophia";
const sophiaDb = db.getSiblingDB(dbName);

// Snowflake do Discord: inteiro positivo ou texto numérico (transição).
const snowflake = {
  anyOf: [
    { bsonType: ["int", "long"], minimum: 1 },
    { bsonType: "string", pattern: "^[0-9]{5,25}$" },
  ],
};
const snowflakeOrNull = { anyOf: [snowflake, { bsonType: "null" }] };
// Coleções novas: snowflake sempre em texto (precisão em JavaScript).
const snowflakeText = { bsonType: "string", pattern: "^[0-9]{5,25}$" };
const snowflakeTextOrNull = {
  anyOf: [snowflakeText, { bsonType: "null" }],
};
const stringOrNull = { bsonType: ["string", "null"] };
const color = { bsonType: ["int", "long"], minimum: 0, maximum: 16777215 };

const collections = {
  // --- Já existem (bot/storage.py) -------------------------------------
  guild_configs: {
    validator: {
      $jsonSchema: {
        bsonType: "object",
        required: ["guild_id", "prefix"],
        properties: {
          guild_id: snowflake,
          guild_name: { bsonType: "string" },
          prefix: { bsonType: "string", minLength: 1, maxLength: 3, pattern: "^\\S+$" },
          commands_enabled: { bsonType: "bool" },
          mention_reply_enabled: { bsonType: "bool" },
          button_roles_enabled: { bsonType: "bool" },
          reaction_roles_enabled: { bsonType: "bool" },
          welcome_enabled: { bsonType: "bool" },
          farewell_enabled: { bsonType: "bool" },
          mention_message: { bsonType: "string", maxLength: 500 },
          welcome_channel_id: snowflakeOrNull,
          farewell_channel_id: snowflakeOrNull,
          welcome_title: { bsonType: "string", maxLength: 256 },
          farewell_title: { bsonType: "string", maxLength: 256 },
          welcome_description: { bsonType: "string", maxLength: 2000 },
          farewell_description: { bsonType: "string", maxLength: 2000 },
          welcome_color: color,
          farewell_color: color,
          welcome_image_url: { bsonType: "string", maxLength: 2048 },
          farewell_image_url: { bsonType: "string", maxLength: 2048 },
          active: { bsonType: "bool" },
        },
      },
    },
    indexes: [{ keys: { active: 1 }, options: { name: "active_1" } }],
  },

  reaction_role_panels: {
    validator: {
      $jsonSchema: {
        bsonType: "object",
        required: ["id", "guild_id", "channel_id", "mode", "pairs"],
        properties: {
          id: { bsonType: "string", minLength: 1 },
          guild_id: snowflake,
          channel_id: snowflake,
          message_id: snowflakeOrNull,
          title: { bsonType: "string", maxLength: 256 },
          description: { bsonType: "string", maxLength: 2000 },
          mode: {
            enum: ["normal", "unique", "binding", "verify", "drop", "reversed"],
          },
          pairs: {
            bsonType: "array",
            minItems: 1,
            maxItems: 20,
            items: {
              bsonType: "object",
              required: ["emoji_key", "role_id"],
              properties: {
                emoji: { bsonType: "string" },
                emoji_key: { bsonType: "string", minLength: 1 },
                emoji_name: { bsonType: "string" },
                emoji_id: snowflakeOrNull,
                animated: { bsonType: "bool" },
                role_id: snowflake,
                label: { bsonType: "string", maxLength: 80 },
              },
            },
          },
        },
      },
    },
    indexes: [
      { keys: { guild_id: 1 }, options: { name: "guild_id_1" } },
      {
        keys: { guild_id: 1, channel_id: 1, message_id: 1 },
        options: {
          name: "guild_channel_message_unique",
          unique: true,
          partialFilterExpression: { message_id: { $type: "string" } },
        },
      },
    ],
  },

  button_role_bindings: {
    validator: {
      $jsonSchema: {
        bsonType: "object",
        required: ["custom_id", "role_id"],
        properties: {
          custom_id: {
            bsonType: "string",
            pattern: "^sophia:role:[a-z0-9][a-z0-9_-]{0,63}$",
          },
          role_id: snowflake,
          label: { bsonType: "string" },
          guild_id: snowflakeOrNull,
        },
      },
    },
    indexes: [{ keys: { guild_id: 1 }, options: { name: "guild_id_1" } }],
  },

  // --- Propostas (docs/data-model.md) -----------------------------------
  users: {
    validator: {
      $jsonSchema: {
        bsonType: "object",
        required: ["user_id", "username"],
        properties: {
          user_id: snowflakeText,
          username: { bsonType: "string", minLength: 1 },
          global_name: stringOrNull,
          avatar: stringOrNull,
          first_login_at: { bsonType: "date" },
          last_login_at: { bsonType: "date" },
        },
      },
    },
    indexes: [
      { keys: { last_login_at: -1 }, options: { name: "last_login_at_-1" } },
    ],
  },

  panel_sessions: {
    validator: {
      $jsonSchema: {
        bsonType: "object",
        required: ["user_id", "issued_at", "expires_at"],
        properties: {
          session_id_hash: { bsonType: "string", minLength: 1 },
          user_id: snowflakeText,
          issued_at: { bsonType: "date" },
          expires_at: { bsonType: "date" },
          csrf_token_hash: { bsonType: "string" },
          // Tokens do Discord só criptografados no app; nunca texto puro.
          access_token_ciphertext: stringOrNull,
          refresh_token_ciphertext: stringOrNull,
          username: { bsonType: "string" },
          global_name: stringOrNull,
          avatar: stringOrNull,
          discriminator: stringOrNull,
          last_seen_at: { bsonType: ["date", "null"] },
          access_token_expires_at: { bsonType: ["date", "null"] },
          scopes: { bsonType: "array", items: { bsonType: "string" } },
        },
      },
    },
    indexes: [
      {
        keys: { expires_at: 1 },
        options: { name: "expires_at_ttl", expireAfterSeconds: 0 },
      },
      { keys: { user_id: 1 }, options: { name: "user_id_1" } },
    ],
  },

  // Estado/preferências por usuário, separado da sessão (sem TTL): sobrevive
  // à expiração do token e é restaurado no próximo login/bootstrap.
  panel_states: {
    validator: {
      $jsonSchema: {
        bsonType: "object",
        required: ["user_id", "theme", "locale"],
        properties: {
          user_id: snowflakeText,
          selected_guild_id: snowflakeOrNull,
          current_module_id: stringOrNull,
          theme: { enum: ["system", "light", "dark"] },
          locale: { bsonType: "string", minLength: 2 },
          breadcrumb: { bsonType: "array", items: { bsonType: "object" } },
          created_at: { bsonType: "date" },
          updated_at: { bsonType: "date" },
        },
      },
    },
    indexes: [
      { keys: { updated_at: -1 }, options: { name: "updated_at_-1" } },
      { keys: { selected_guild_id: 1 }, options: { name: "selected_guild_id_1" } },
    ],
  },

  // Auditoria existente (bot/audit.py): occurred_at/actor/action.
  audit_events: {
    validator: {
      $jsonSchema: {
        bsonType: "object",
        required: ["id", "occurred_at", "action"],
        properties: {
          id: { bsonType: "string", minLength: 1 },
          occurred_at: { bsonType: ["date", "string"] },
          actor_id: { bsonType: "string" },
          actor_name: { bsonType: "string" },
          action: { bsonType: "string", minLength: 1 },
          guild_id: snowflakeOrNull,
          details: { bsonType: "object" },
        },
      },
    },
    indexes: [
      {
        keys: { guild_id: 1, occurred_at: -1 },
        options: { name: "guild_occurred_at" },
      },
      {
        keys: { actor_id: 1, occurred_at: -1 },
        options: { name: "actor_occurred_at" },
      },
      {
        keys: { action: 1, occurred_at: -1 },
        options: { name: "action_occurred_at" },
      },
    ],
  },

  embed_templates: {
    validator: {
      $jsonSchema: {
        bsonType: "object",
        required: ["name", "payload"],
        properties: {
          guild_id: snowflakeTextOrNull,
          owner_user_id: snowflakeTextOrNull,
          name: { bsonType: "string", minLength: 1 },
          variables: { bsonType: "array", items: { bsonType: "string" } },
          payload: { bsonType: "object" },
          created_at: { bsonType: "date" },
          updated_at: { bsonType: "date" },
        },
      },
    },
    indexes: [
      {
        keys: { guild_id: 1, name: 1 },
        options: { name: "guild_name" },
      },
      { keys: { owner_user_id: 1 }, options: { name: "owner_user_id_1" } },
    ],
  },

  scheduled_messages: {
    validator: {
      $jsonSchema: {
        bsonType: "object",
        required: ["name", "run_at", "recurrence", "enabled", "payload"],
        properties: {
          guild_id: snowflakeTextOrNull,
          channel_id: snowflakeTextOrNull,
          template_id: stringOrNull,
          name: { bsonType: "string", minLength: 1 },
          run_at: { bsonType: "date" },
          recurrence: { enum: ["once", "daily", "weekly"] },
          enabled: { bsonType: "bool" },
          last_run_at: { bsonType: ["date", "null"] },
          payload: { bsonType: "object" },
          created_at: { bsonType: "date" },
          updated_at: { bsonType: "date" },
        },
      },
    },
    indexes: [
      {
        keys: { enabled: 1, run_at: 1 },
        options: { name: "enabled_run_at" },
      },
      {
        keys: { guild_id: 1, run_at: 1 },
        options: { name: "guild_run_at" },
      },
    ],
  },


  // RBAC: usuário de administração tem perfis; perfil tem permissões;
  // permissão libera funcionalidades (docs/data-model.md).
  features: {
    validator: {
      $jsonSchema: {
        bsonType: "object",
        required: ["id", "name"],
        properties: {
          id: { bsonType: "string", pattern: "^[a-z][a-z0-9_.-]*$" },
          name: { bsonType: "string", minLength: 1 },
          description: { bsonType: "string" },
          active: { bsonType: "bool" },
          created_at: { bsonType: "date" },
          updated_at: { bsonType: "date" },
        },
      },
    },
    indexes: [{ keys: { active: 1 }, options: { name: "active_1" } }],
  },

  permissions: {
    validator: {
      $jsonSchema: {
        bsonType: "object",
        required: ["id", "name", "feature_ids"],
        properties: {
          id: { bsonType: "string", pattern: "^[a-z][a-z0-9_.-]*$" },
          name: { bsonType: "string", minLength: 1 },
          feature_ids: {
            bsonType: "array",
            items: { bsonType: "string", pattern: "^[a-z][a-z0-9_.-]*$" },
          },
          description: { bsonType: "string" },
          active: { bsonType: "bool" },
          created_at: { bsonType: "date" },
          updated_at: { bsonType: "date" },
        },
      },
    },
    indexes: [
      { keys: { feature_ids: 1 }, options: { name: "feature_ids_1" } },
      { keys: { active: 1 }, options: { name: "active_1" } },
    ],
  },

  profiles: {
    validator: {
      $jsonSchema: {
        bsonType: "object",
        required: ["id", "name", "permission_ids"],
        properties: {
          id: { bsonType: "string", pattern: "^[a-z][a-z0-9_.-]*$" },
          name: { bsonType: "string", minLength: 1 },
          permission_ids: {
            bsonType: "array",
            items: { bsonType: "string", pattern: "^[a-z][a-z0-9_.-]*$" },
          },
          description: { bsonType: "string" },
          active: { bsonType: "bool" },
          created_at: { bsonType: "date" },
          updated_at: { bsonType: "date" },
        },
      },
    },
    indexes: [
      { keys: { permission_ids: 1 }, options: { name: "permission_ids_1" } },
      { keys: { active: 1 }, options: { name: "active_1" } },
    ],
  },

  // Usuário de administração existente (bot/admin_users.py): _id é o
  // username, profile é único e a senha só existe como hash PBKDF2.
  // Sem usuário semeado: crie com
  // `python -m mabgeek_discord panel-admin create <username>`.
  admin_users: {
    validator: {
      $jsonSchema: {
        bsonType: "object",
        required: ["username", "password_hash", "profile"],
        properties: {
          username: {
            bsonType: "string",
            pattern: "^[a-z0-9][a-z0-9_.-]{2,63}$",
          },
          password_hash: {
            bsonType: "string",
            pattern: "^pbkdf2_sha256\\$[0-9]+\\$[^$]+\\$[^$]+$",
          },
          disabled: { bsonType: "bool" },
          profile: {
            enum: ["admin", "operator", "auditor", "viewer",
                   "developer", "project_manager"],
          },
          permissions: {
            bsonType: "array",
            items: { bsonType: "string" },
          },
          created_at: { bsonType: ["date", "string"] },
          created_by: { bsonType: "string" },
        },
      },
    },
    indexes: [
      { keys: { profile: 1 }, options: { name: "profile_1" } },
      { keys: { disabled: 1 }, options: { name: "disabled_1" } },
    ],
  },

  // Time de desenvolvimento: cadastro organizacional, sem dado sensível
  // nem segredo. Contatos só de trabalho e opcionais.
  team_members: {
    validator: {
      $jsonSchema: {
        bsonType: "object",
        required: ["name", "role", "panel_access", "active"],
        properties: {
          name: { bsonType: "string", minLength: 1 },
          role: {
            enum: [
              "tech_leader",
              "developer",
              "project_manager",
              "product_owner",
              "designer",
              "qa",
              "devops",
              "other",
            ],
          },
          panel_access: { enum: ["none", "viewer", "admin"] },
          active: { bsonType: "bool" },
          work_email: {
            anyOf: [
              { bsonType: "string", pattern: "^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$" },
              { bsonType: "null" },
            ],
          },
          discord_user_id: snowflakeTextOrNull,
          github_login: stringOrNull,
          slack_user_id: stringOrNull,
          trello_username: stringOrNull,
          created_at: { bsonType: "date" },
          updated_at: { bsonType: "date" },
        },
      },
    },
    indexes: [
      {
        keys: { active: 1, role: 1 },
        options: { name: "active_role" },
      },
      {
        keys: { discord_user_id: 1 },
        options: {
          name: "discord_user_id_unique",
          unique: true,
          partialFilterExpression: { discord_user_id: { $type: "string" } },
        },
      },
      {
        keys: { github_login: 1 },
        options: {
          name: "github_login_unique",
          unique: true,
          partialFilterExpression: { github_login: { $type: "string" } },
        },
      },
      {
        keys: { slack_user_id: 1 },
        options: {
          name: "slack_user_id_unique",
          unique: true,
          partialFilterExpression: { slack_user_id: { $type: "string" } },
        },
      },
      {
        keys: { trello_username: 1 },
        options: {
          name: "trello_username_unique",
          unique: true,
          partialFilterExpression: { trello_username: { $type: "string" } },
        },
      },
    ],
  },
  // Módulos por servidor (bot/guild_modules.py): moderação/suporte/
  // conteúdo/voz — config, tickets, anúncios e casos de moderação.
  guild_module_configs: {
    validator: {
      $jsonSchema: {
        bsonType: "object",
        required: ["guild_id", "module_id", "enabled", "settings"],
        properties: {
          guild_id: snowflakeText,
          module_id: { enum: ["moderacao", "suporte", "conteudo", "voz"] },
          enabled: { bsonType: "bool" },
          settings: { bsonType: "object" },
          updated_by: { bsonType: "string" },
          created_at: { bsonType: "date" },
          updated_at: { bsonType: "date" },
        },
      },
    },
    indexes: [
      { keys: { guild_id: 1, module_id: 1 }, options: { name: "guild_module" } },
    ],
  },

  support_tickets: {
    validator: {
      $jsonSchema: {
        bsonType: "object",
        required: ["id", "guild_id", "subject", "status", "priority"],
        properties: {
          id: { bsonType: "string" },
          guild_id: snowflakeText,
          subject: { bsonType: "string", minLength: 1, maxLength: 120 },
          description: { bsonType: "string", maxLength: 2000 },
          category: { bsonType: "string" },
          priority: { enum: ["low", "normal", "high"] },
          status: { enum: ["open", "in_progress", "resolved", "closed"] },
          requester_user_id: { bsonType: "string" },
          requester_name: { bsonType: "string" },
          assigned_to_user_id: snowflakeTextOrNull,
          created_at: { bsonType: "date" },
          updated_at: { bsonType: "date" },
        },
      },
    },
    indexes: [
      { keys: { guild_id: 1, status: 1 }, options: { name: "guild_status" } },
    ],
  },

  announcements: {
    validator: {
      $jsonSchema: {
        bsonType: "object",
        required: ["id", "guild_id", "title", "status"],
        properties: {
          id: { bsonType: "string" },
          guild_id: snowflakeText,
          title: { bsonType: "string", minLength: 1, maxLength: 200 },
          body: { bsonType: "string", maxLength: 4000 },
          channel_id: snowflakeTextOrNull,
          status: {
            enum: ["draft", "scheduled", "approved", "published", "cancelled"],
          },
          scheduled_for: stringOrNull,
          message_id: snowflakeTextOrNull,
          created_by: { bsonType: "string" },
          created_at: { bsonType: "date" },
          updated_at: { bsonType: "date" },
          published_at: stringOrNull,
        },
      },
    },
    indexes: [
      { keys: { guild_id: 1, status: 1 }, options: { name: "guild_status" } },
    ],
  },

  moderation_cases: {
    validator: {
      $jsonSchema: {
        bsonType: "object",
        required: ["id", "guild_id", "action"],
        properties: {
          id: { bsonType: "string" },
          guild_id: snowflakeText,
          action: {
            enum: ["warn", "note", "timeout", "kick", "ban", "automod_block"],
          },
          target_user_id: snowflakeTextOrNull,
          target_name: { bsonType: "string" },
          reason: { bsonType: "string", maxLength: 500 },
          actor_user_id: { bsonType: "string" },
          actor_name: { bsonType: "string" },
          duration_minutes: { bsonType: ["int", "long", "null"] },
          created_at: { bsonType: "date" },
        },
      },
    },
    indexes: [
      { keys: { guild_id: 1, created_at: -1 }, options: { name: "guild_recent" } },
    ],
  },

};

const existing = sophiaDb.getCollectionNames();
for (const [name, spec] of Object.entries(collections)) {
  if (!existing.includes(name)) {
    sophiaDb.createCollection(name, {
      validator: spec.validator,
      validationLevel: "moderate",
      validationAction: "error",
    });
    print(`coleção criada: ${name}`);
  } else {
    sophiaDb.runCommand({
      collMod: name,
      validator: spec.validator,
      validationLevel: "moderate",
      validationAction: "error",
    });
    print(`coleção já existia, validador reaplicado: ${name}`);
  }
  const collection = sophiaDb.getCollection(name);
  for (const index of spec.indexes) {
    collection.createIndex(index.keys, index.options);
  }
  print(`índices garantidos: ${name} (${spec.indexes.length})`);
}

// Catálogo RBAC padrão (mesmo de bot/registry.py): upsert por código,
// idempotente, sem criar usuário nem senha.
const now = new Date();
const featureCatalog = [
  ["dashboard.view", "Ver dashboard de status"],
  ["monitoring.view", "Ver monitoramento"],
  ["events.view", "Ver registro de eventos/auditoria"],
  ["team.view", "Ver time de desenvolvimento"],
  ["team.manage", "Gerenciar time de desenvolvimento"],
  ["admin_users.manage", "Gerenciar usuários de administração"],
  ["guild_config.view", "Ver configuração do servidor"],
  ["guild_config.edit", "Editar configuração do servidor"],
  ["reaction_roles.view", "Ver cargos por reação"],
  ["reaction_roles.publish", "Publicar cargos por reação"],
  ["button_roles.edit", "Editar botões de cargo"],
  ["embeds.post", "Postar embed em canal"],
  ["embeds.schedule", "Agendar embed"],
];
for (const [id, name] of featureCatalog) {
  sophiaDb.getCollection("features").updateOne(
    { _id: id },
    {
      $set: { id, name, description: "", active: true, updated_at: now },
      $setOnInsert: { created_at: now },
    },
    { upsert: true }
  );
}
const permissionCatalog = [
  ["panel.view", "Visualizar painel",
    ["dashboard.view", "monitoring.view", "guild_config.view",
     "reaction_roles.view"]],
  ["panel.edit", "Editar painel",
    ["guild_config.edit", "reaction_roles.publish", "button_roles.edit",
     "embeds.post", "embeds.schedule"]],
  ["team.view", "Visualizar time", ["team.view"]],
  ["team.manage", "Gerenciar time e acessos",
    ["team.view", "team.manage", "admin_users.manage"]],
  ["events.view", "Visualizar auditoria", ["events.view"]],
  ["users.manage", "Gerenciar usuários", ["users.manage"]],
];
for (const [id, name, featureIds] of permissionCatalog) {
  sophiaDb.getCollection("permissions").updateOne(
    { _id: id },
    {
      $set: {
        id, name, feature_ids: featureIds, description: "",
        active: true, updated_at: now,
      },
      $setOnInsert: { created_at: now },
    },
    { upsert: true }
  );
}
const profileCatalog = [
  ["admin", "Administrador",
    ["panel.view", "panel.edit", "team.manage", "events.view",
     "users.manage"]],
  ["operator", "Operador", ["panel.view", "events.view"]],
  ["auditor", "Auditor", ["events.view"]],
  ["developer", "Desenvolvedor", ["panel.view", "panel.edit", "events.view"]],
  ["project_manager", "Gerente de projetos",
    ["panel.view", "team.view", "events.view"]],
  ["viewer", "Somente leitura", ["panel.view"]],
];
for (const [id, name, permissionIds] of profileCatalog) {
  sophiaDb.getCollection("profiles").updateOne(
    { _id: id },
    {
      $set: {
        id, name, permission_ids: permissionIds, description: "",
        active: true, updated_at: now,
      },
      $setOnInsert: { created_at: now },
    },
    { upsert: true }
  );
}
print("catálogo RBAC semeado (funcionalidades/permissões/perfis).");
print(`MongoDB da Sophia pronto no banco "${dbName}".`);

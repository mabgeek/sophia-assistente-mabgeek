"""CLI da Sophia — Assistente Mab Geek (saída JSON).

Uso: python -m mabgeek_discord <guilds|channels|messages|download|sync|bot|invite-url|panel|panel-admin|rbac-seed>
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict

from .client import DiscordAPIError, DiscordClient, MissingTokenError


def build_parser() -> argparse.ArgumentParser:
    """Monta os subcomandos: guilds, channels, messages e download."""
    parser = argparse.ArgumentParser(prog="mabgeek-discord", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("guilds", help="Lista os servidores do bot")
    p = sub.add_parser("channels", help="Lista os canais de um servidor")
    p.add_argument("guild_id")
    p = sub.add_parser("messages", help="Lê mensagens recentes de um canal")
    p.add_argument("channel_id")
    p.add_argument("--limit", type=int, default=50)
    p = sub.add_parser("download", help="Baixa anexos recentes de um canal para uma pasta")
    p.add_argument("channel_id")
    p.add_argument("dest")
    p.add_argument("--limit", type=int, default=50)
    p = sub.add_parser("sync", help="MVP: servidores/canais/mensagens/anexos organizados p/ Dropbox")
    p.add_argument("--dest", default="sophia-arquivo", help="Pasta local (ex.: pasta do Dropbox)")
    p.add_argument("--guild-id", default=None)
    p.add_argument("--channel-id", action="append", dest="channel_ids", default=None)
    p.add_argument("--limit", type=int, default=50)
    p.add_argument("--dropbox", action="store_true", help="Enviar direto ao Dropbox (DROPBOX_ACCESS_TOKEN)")
    p.add_argument("--dropbox-root", default="/Sophia")
    p = sub.add_parser("bot", help="Sobe o bot online (Gateway); fica online até ser parado")
    p.add_argument("--check", action="store_true",
                   help="Só valida a configuração (sem conectar) e sai")
    p = sub.add_parser(
        "invite-url",
        help="Gera o link para adicionar a Sophia a qualquer servidor (sem token)",
    )
    p.add_argument("--client-id", default=None,
                   help="Client ID da aplicação (padrão: variável DISCORD_CLIENT_ID)")
    p = sub.add_parser(
        "panel", help="Sobe o painel web de administração (SSO Discord + config por servidor)"
    )
    p.add_argument("--host", default=None, help="Endereço (padrão: SOPHIA_PANEL_HOST ou 127.0.0.1)")
    p.add_argument("--port", type=int, default=None,
                   help="Porta (padrão: SOPHIA_PANEL_PORT ou 8000)")
    p.add_argument("--check", action="store_true",
                   help="Só valida a configuração (sem subir o servidor) e sai")
    p = sub.add_parser(
        "panel-admin",
        help="Gerencia usuários próprios da administração do time (usuário/senha)",
    )
    p.add_argument("action", choices=["create", "list", "reset-password", "disable", "enable", "delete"])
    p.add_argument("username", nargs="?", default=None)
    p.add_argument("--profile", default="admin",
                   choices=["admin", "operator", "auditor", "viewer"],
                   help="Perfil RBAC ao criar (padrão: admin)")
    p = sub.add_parser(
        "publish-patch-notes",
        help="Posta a entrada mais recente das patch notes como embed única "
             "no canal de atualizações (SOPHIA_UPDATES_CHANNEL_ID)",
    )
    p.add_argument("--file", default="docs/patch-notes.md",
                   help="Arquivo de patch notes (padrão: docs/patch-notes.md)")
    p.add_argument("--dry-run", action="store_true",
                   help="Só mostra a embed que seria postada (sem rede/segredo)")
    sub.add_parser(
        "rbac-seed",
        help="Semeia perfis/permissões/funcionalidades padrão (sem criar usuário)",
    )
    return parser


def main(argv: list[str] | None = None, client: DiscordClient | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "publish-patch-notes":
            return _run_publish_patch_notes(file=args.file, dry_run=args.dry_run)
        if args.command == "bot":
            return _run_bot_command(check=args.check)
        if args.command == "invite-url":
            return _run_invite_url_command(client_id=args.client_id)
        if args.command == "panel-admin":
            return _run_panel_admin_command(args.action, args.username, profile=args.profile)
        if args.command == "rbac-seed":
            return _run_rbac_seed_command()
        if args.command == "panel":
            return _run_panel_command(host=args.host, port=args.port, check=args.check)
        bot = client or DiscordClient()
        if args.command == "guilds":
            result = [asdict(g) for g in bot.list_guilds()]
        elif args.command == "channels":
            result = [asdict(c) for c in bot.list_channels(args.guild_id)]
        elif args.command == "messages":
            result = [asdict(m) for m in bot.list_messages(args.channel_id, limit=args.limit)]
        elif args.command == "sync":
            from .mvp import DropboxStorage, LocalStorage, ReadonlySyncService
            storage = (DropboxStorage(root=args.dropbox_root) if args.dropbox
                       else LocalStorage(args.dest))
            manifest = ReadonlySyncService(bot, storage).sync(
                guild_id=args.guild_id, channel_ids=args.channel_ids, limit=args.limit)
            result = manifest.to_dict()
        else:  # download
            paths = bot.download_recent_attachments(args.channel_id, args.dest, limit=args.limit)
            result = {"downloaded": [str(p) for p in paths]}
    except (MissingTokenError, DiscordAPIError, RuntimeError, ValueError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def _run_publish_patch_notes(file: str, dry_run: bool = False) -> int:
    """Comando ``publish-patch-notes``: embed única no canal de atualizações.

    Segredos só por ambiente: DISCORD_BOT_TOKEN (já existente) e
    SOPHIA_UPDATES_CHANNEL_ID (ID do canal, só no .env da VM).
    """
    from pathlib import Path

    from .patch_notes import PatchNotesError, dry_run as patch_dry_run, publish_latest

    try:
        result = patch_dry_run(Path(file)) if dry_run else publish_latest(Path(file))
    except (PatchNotesError, MissingTokenError, DiscordAPIError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def _run_invite_url_command(client_id: str | None = None) -> int:
    """Comando ``invite-url``: link OAuth2 público, sem precisar do token."""
    from .bot.invite import create_invite_link, permission_details

    resolved = (client_id or os.environ.get("DISCORD_CLIENT_ID", "")).strip()
    if not resolved:
        print(json.dumps(
            {"error": "Informe o Client ID da aplicação Sophia: "
                      "--client-id <id> ou variável DISCORD_CLIENT_ID "
                      "(Discord Developer Portal → Sophia → OAuth2 → General). "
                      "O Client ID é público; o token do bot não é usado aqui."},
            ensure_ascii=False), file=sys.stderr)
        return 1
    invite = create_invite_link(resolved)  # ValueError se o ID for inválido
    result = {
        **invite.to_dict(),
        "permissions_detail": [
            {"name": detail.name, "reason": detail.reason_pt_br}
            for detail in permission_details()
        ],
        "note": "Para funcionar em servidores de outras pessoas, ligue "
                "Public Bot no Developer Portal (Bot → Public Bot). "
                "Ver docs/multi-server.md.",
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def _run_panel_command(host: str | None = None, port: int | None = None,
                       check: bool = False) -> int:
    """Comando ``panel``: valida a config e, sem --check, sobe o painel web."""
    from dataclasses import replace

    from .panel.config import PanelConfig
    from .sso.config import MissingSsoConfigError

    try:
        config = PanelConfig.from_env()
    except MissingSsoConfigError as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    if host:
        config = replace(config, host=host)
    if port:
        config = replace(config, port=port)
    if check:
        print(json.dumps({"panel": "config-ok", **config.safe_summary()},
                         ensure_ascii=False, indent=2))
        return 0
    from .panel.server import run_panel

    run_panel(config)  # bloqueante: Ctrl+C para parar
    return 0


def _run_bot_command(check: bool = False) -> int:
    """Comando ``bot``: valida a config e, sem --check, sobe o Gateway."""
    from .bot.config import BotConfig

    config = BotConfig.from_env()  # levanta MissingTokenError sem token
    if check:
        try:
            import discord  # noqa: F401
            discord_installed = True
        except ImportError:
            discord_installed = False
        print(json.dumps({"bot": "config-ok", "discord_py_installed": discord_installed,
                          **config.safe_summary()}, ensure_ascii=False, indent=2))
        return 0 if discord_installed else 1
    try:
        import discord  # noqa: F401  (dependência opcional [bot])
        from .bot.adapter import run_bot
    except ImportError:
        print(json.dumps({"error": "discord.py não instalado. Rode: pip install '.[bot]'"},
                         ensure_ascii=False), file=sys.stderr)
        return 1
    run_bot(config)  # bloqueante: processo persistente (Ctrl+C para parar)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


def _run_panel_admin_command(action: str, username: str | None, profile: str = "admin") -> int:
    """Cria/gere contas admin do time; senha via prompt oculto (getpass).

    Alternativa p/ automação: SOPHIA_ADMIN_NEW_PASSWORD no ambiente
    (nunca como argumento, que apareceria no histórico/processos).
    Só o hash PBKDF2 é gravado — senha em texto puro em nenhum lugar.
    """
    import getpass

    from .bot.admin_users import AdminUser, hash_password, validate_username
    from .bot.storage import StorageConfig, create_repositories

    storage = StorageConfig.from_env(
        admin_users_file=os.environ.get("SOPHIA_ADMIN_USERS_FILE") or "admin_users.json",
        audit_events_file=os.environ.get("SOPHIA_AUDIT_EVENTS_FILE") or "audit_events.json",
    )
    repositories = create_repositories(storage)
    users = repositories.admin_users
    assert users is not None
    if action == "list":
        print(json.dumps({"users": [u.public_dict() for u in users.list_all()]},
                         ensure_ascii=False, indent=2))
        return 0
    if not username:
        print(json.dumps({"error": "Informe o usuário."}, ensure_ascii=False),
              file=sys.stderr)
        return 1
    name = validate_username(username)
    existing = users.get(name)
    if action == "create" and existing is not None:
        print(json.dumps({"error": f"Usuário admin já existe: {name}"},
                         ensure_ascii=False), file=sys.stderr)
        return 1
    if action != "create" and existing is None:
        print(json.dumps({"error": f"Usuário admin não encontrado: {name}"},
                         ensure_ascii=False), file=sys.stderr)
        return 1
    if action in ("create", "reset-password"):
        password = os.environ.get("SOPHIA_ADMIN_NEW_PASSWORD") or ""
        if not password:
            password = getpass.getpass(f"Senha para {name} (mín. 12 caracteres): ")
            confirm = getpass.getpass("Repita a senha: ")
            if password != confirm:
                print(json.dumps({"error": "As senhas não conferem."},
                                 ensure_ascii=False), file=sys.stderr)
                return 1
        if action == "create":
            users.save(AdminUser(username=name,
                                 password_hash=hash_password(password),
                                 created_by="cli", profile=profile))
        else:
            from dataclasses import replace
            users.save(replace(existing, password_hash=hash_password(password)))
    elif action in ("disable", "enable"):
        from dataclasses import replace
        users.save(replace(existing, disabled=action == "disable"))
    elif action == "delete":
        users.delete(name)
    print(json.dumps({"ok": True, "action": action, "username": name},
                     ensure_ascii=False))
    return 0


def _run_rbac_seed_command() -> int:
    """Comando ``rbac-seed``: catálogo RBAC padrão, idempotente, sem usuário.

    Usuário de administração continua sendo criado pelo ``panel-admin``
    (senha via prompt oculto, só hash gravado).
    """
    from .bot.registry import seed_rbac
    from .bot.storage import StorageConfig, create_repositories

    repositories = create_repositories(StorageConfig.from_env())
    result = {
        "rbac_seed": seed_rbac(
            repositories.features, repositories.permissions, repositories.profiles
        ),
        "storage_backend": repositories.backend,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0

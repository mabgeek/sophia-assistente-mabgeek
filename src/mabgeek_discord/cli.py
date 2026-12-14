"""CLI da Sophia — Assistente Mab Geek (saída JSON).

Uso: python -m mabgeek_discord <guilds|channels|messages|download>
"""

from __future__ import annotations

import argparse
import json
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
    return parser


def main(argv: list[str] | None = None, client: DiscordClient | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        bot = client or DiscordClient()
        if args.command == "guilds":
            result = [asdict(g) for g in bot.list_guilds()]
        elif args.command == "channels":
            result = [asdict(c) for c in bot.list_channels(args.guild_id)]
        elif args.command == "messages":
            result = [asdict(m) for m in bot.list_messages(args.channel_id, limit=args.limit)]
        else:  # download
            paths = bot.download_recent_attachments(args.channel_id, args.dest, limit=args.limit)
            result = {"downloaded": [str(p) for p in paths]}
    except (MissingTokenError, DiscordAPIError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

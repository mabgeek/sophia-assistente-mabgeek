"""Comando de embed (``!embed`` e ``/embed``): monta um embed único.

Sintaxe do comando de prefixo (segmentos separados por ``|``)::

    !embed Título | Descrição | cor: #5865F2 | imagem: https://… |
           rodapé: texto | campo: Nome=Valor | campo: Nome=Valor inline

O primeiro segmento é o título; o segundo (sem chave) é a descrição.
Chaves aceitas: ``cor``/``color``, ``imagem``/``image``,
``miniatura``/``thumbnail``, ``rodapé``/``rodape``/``footer``,
``imagem do rodapé``/``footer_image`` (a imagem no rodapé do embed
único pedido pelo Sr. Cléo), ``descrição``/``descricao`` e
``campo``/``field`` (repetível, ``Nome=Valor``, sufixo `` inline``
para campo lado a lado). Limites são os do Discord; erro de sintaxe
vira mensagem clara de uso, nunca exceção para o usuário.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

MAX_TITLE = 256
MAX_DESCRIPTION = 4096
MAX_FOOTER = 2048
MAX_FIELD_NAME = 256
MAX_FIELD_VALUE = 1024
MAX_FIELDS = 25
MAX_URL = 2048
DEFAULT_COLOR = 0x5865F2  # blurple; linha lateral do embed único

_NAMED_COLORS = {
    "azul": 0x5865F2, "verde": 0x2ECC71, "vermelho": 0xE74C3C,
    "amarelo": 0xF1C40F, "roxo": 0x9B59B6, "rosa": 0xE91E63,
    "laranja": 0xE67E22, "preto": 0x000000, "branco": 0xFFFFFF,
}


class EmbedCommandError(ValueError):
    """Erro de uso do comando de embed (mensagem pronta para o usuário)."""


@dataclass(frozen=True)
class EmbedField:
    name: str
    value: str
    inline: bool = False


@dataclass(frozen=True)
class EmbedSpec:
    title: str
    description: str = ""
    color: int = DEFAULT_COLOR
    image_url: str = ""
    thumbnail_url: str = ""
    footer_text: str = ""
    footer_image_url: str = ""
    fields: tuple[EmbedField, ...] = field(default_factory=tuple)

    def to_embed_dict(self) -> dict[str, object]:
        """Dict no formato do Discord (``discord.Embed.from_dict``)."""
        embed: dict[str, object] = {"title": self.title, "color": self.color}
        if self.description:
            embed["description"] = self.description
        if self.fields:
            embed["fields"] = [
                {"name": item.name, "value": item.value, "inline": item.inline}
                for item in self.fields
            ]
        if self.image_url:
            embed["image"] = {"url": self.image_url}
        if self.thumbnail_url:
            embed["thumbnail"] = {"url": self.thumbnail_url}
        if self.footer_text or self.footer_image_url:
            footer: dict[str, object] = {"text": self.footer_text or "Sophia"}
            if self.footer_image_url:
                footer["icon_url"] = self.footer_image_url
            embed["footer"] = footer
        return embed


def parse_color(raw: str) -> int:
    text = (raw or "").strip().lower()
    if text in _NAMED_COLORS:
        return _NAMED_COLORS[text]
    match = re.fullmatch(r"#?([0-9a-f]{6})", text)
    if match:
        return int(match.group(1), 16)
    raise EmbedCommandError(
        f"Cor inválida: {raw!r}. Use hexadecimal (ex.: #5865F2) ou um nome "
        f"({', '.join(sorted(_NAMED_COLORS))})."
    )


def _check_url(raw: str, label: str) -> str:
    url = (raw or "").strip()
    if not url:
        return ""
    if len(url) > MAX_URL or not url.startswith(("https://", "http://")):
        raise EmbedCommandError(f"{label} deve ser uma URL http(s) válida.")
    return url


def build_embed_spec(
    *,
    title: str,
    description: str = "",
    color: str | int | None = None,
    image_url: str = "",
    thumbnail_url: str = "",
    footer_text: str = "",
    footer_image_url: str = "",
    fields: tuple[EmbedField, ...] = (),
) -> EmbedSpec:
    """Valida e monta o embed (usado por ``!embed`` e por ``/embed``)."""
    title = (title or "").strip()
    if not title:
        raise EmbedCommandError("Informe ao menos o título do embed.")
    if len(title) > MAX_TITLE:
        raise EmbedCommandError(f"Título deve ter no máximo {MAX_TITLE} caracteres.")
    description = (description or "").strip()
    if len(description) > MAX_DESCRIPTION:
        raise EmbedCommandError(
            f"Descrição deve ter no máximo {MAX_DESCRIPTION} caracteres.")
    footer_text = (footer_text or "").strip()
    if len(footer_text) > MAX_FOOTER:
        raise EmbedCommandError(f"Rodapé deve ter no máximo {MAX_FOOTER} caracteres.")
    if len(fields) > MAX_FIELDS:
        raise EmbedCommandError(f"No máximo {MAX_FIELDS} campos por embed.")
    for item in fields:
        if not item.name.strip() or not item.value.strip():
            raise EmbedCommandError("Campo precisa de nome e valor (Nome=Valor).")
        if len(item.name) > MAX_FIELD_NAME or len(item.value) > MAX_FIELD_VALUE:
            raise EmbedCommandError(
                f"Campo: nome até {MAX_FIELD_NAME} e valor até {MAX_FIELD_VALUE} caracteres.")
    parsed_color = (
        DEFAULT_COLOR if color in (None, "")
        else color if isinstance(color, int) else parse_color(str(color))
    )
    if not 0 <= parsed_color <= 0xFFFFFF:
        raise EmbedCommandError("Cor fora do intervalo válido.")
    return EmbedSpec(
        title=title, description=description, color=parsed_color,
        image_url=_check_url(image_url, "imagem"),
        thumbnail_url=_check_url(thumbnail_url, "miniatura"),
        footer_text=footer_text,
        footer_image_url=_check_url(footer_image_url, "imagem do rodapé"),
        fields=tuple(fields),
    )


def _parse_field(raw: str) -> EmbedField:
    text = raw.strip()
    inline = False
    if text.lower().endswith(" inline"):
        inline = True
        text = text[: -len(" inline")].rstrip()
    name, sep, value = text.partition("=")
    if not sep:
        raise EmbedCommandError("Campo deve ser `campo: Nome=Valor`.")
    return EmbedField(name.strip(), value.strip(), inline)


_KEYS = {
    "cor": "color", "color": "color",
    "imagem": "image_url", "image": "image_url",
    "miniatura": "thumbnail_url", "thumbnail": "thumbnail_url",
    "rodapé": "footer_text", "rodape": "footer_text", "footer": "footer_text",
    "imagem do rodapé": "footer_image_url", "imagem do rodape": "footer_image_url",
    "footer_image": "footer_image_url",
    "descrição": "description", "descricao": "description",
    "description": "description",
    "título": "title", "titulo": "title", "title": "title",
}


def parse_embed_args(args: str) -> EmbedSpec:
    """Interpreta o texto depois de ``!embed`` (ver docstring do módulo)."""
    segments = [part.strip() for part in (args or "").split("|")]
    segments = [part for part in segments if part]
    if not segments:
        raise EmbedCommandError(
            "Uso: `!embed Título | Descrição | cor: #5865F2 | "
            "imagem: https://… | rodapé: texto | campo: Nome=Valor`")
    values: dict[str, object] = {"title": "", "description": ""}
    fields: list[EmbedField] = []
    positional = 0
    for segment in segments:
        key, sep, value = segment.partition(":")
        normalized = key.strip().lower()
        if sep and normalized in ("campo", "field"):
            fields.append(_parse_field(value))
        elif sep and normalized in _KEYS and not value.strip().startswith("//"):
            values[_KEYS[normalized]] = value.strip()
        elif positional == 0 and not values["title"]:
            values["title"] = segment
            positional += 1
        elif positional <= 1 and not values["description"]:
            values["description"] = segment
            positional += 1
        else:
            raise EmbedCommandError(
                f"Trecho não reconhecido: {segment!r}. Use título, descrição e "
                "chaves cor/imagem/rodapé/campo separadas por `|`.")
    return build_embed_spec(fields=tuple(fields), **values)  # type: ignore[arg-type]

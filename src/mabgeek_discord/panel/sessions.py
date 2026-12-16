"""Sessões do painel no servidor, persistentes e com validade rolante.

O cookie guarda só o ``session_id`` assinado (ver ``sso/session.py``). O
estado autoritativo fica no servidor: no backend configurado
(JSON/MongoDB/relacional, coleção/tabela ``panel_sessions``) ou, sem
repository injetado, em memória (login usuário/senha do time e testes).

Segurança do registro persistido:

- a chave é o **hash HMAC** do ``session_id`` — o id puro não vai ao banco;
- access/refresh token do Discord vão **criptografados** (encrypt-then-MAC
  com chaves derivadas de ``SOPHIA_SESSION_SECRET`` por domínio) e ligados
  ao hash da sessão; texto puro nunca é gravado nem logado;
- o token CSRF é derivado do ``session_id`` + segredo e só o hash dele é
  conferido no registro, então ele sobrevive a reinícios sem ser gravado;
- cada uso válido rola ``expires_at`` para ``agora + TTL`` (7 dias por
  padrão); expirada, a sessão perde acesso e é apagada — configurações de
  servidores e cadastros **não** são tocados.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import threading
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from ..bot.registry import DiscordUserRecord, PanelSessionRecord
from ..sso.domain import DiscordUser

#: Janela rolante padrão da sessão do usuário (modelo aprovado: 7 dias).
DEFAULT_SESSION_TTL_SECONDS = 7 * 24 * 60 * 60
#: Não regrava o registro a cada requisição: rola no máximo 1×/minuto.
ROLL_THROTTLE_SECONDS = 60


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _hmac(secret: str, label: str, value: str = "") -> bytes:
    return hmac.new(
        secret.encode(), f"sophia-session:{label}:{value}".encode(), hashlib.sha256
    ).digest()


def _iso(epoch: int) -> str:
    return datetime.fromtimestamp(epoch, UTC).isoformat().replace("+00:00", "Z")


def _epoch(value: str | None) -> int:
    if not value:
        return 0
    try:
        return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())
    except ValueError:
        return 0


class SessionTokenCipher:
    """Criptografia autenticada dos tokens OAuth guardados no servidor.

    Só stdlib: fluxo de chave HMAC-SHA256 (contador) + encrypt-then-MAC,
    com chaves separadas por domínio derivadas do segredo de sessão e
    contexto amarrado ao hash da sessão/campo (ciphertext não migra entre
    sessões). Trocar ``SOPHIA_SESSION_SECRET`` invalida os registros.
    """

    def __init__(self, secret: str) -> None:
        if not secret:
            raise ValueError("segredo de sessão é obrigatório para persistir tokens.")
        self._secret = secret
        self._enc_key = _hmac(secret, "token-encryption-key")
        self._mac_key = _hmac(secret, "token-mac-key")

    def hash_value(self, label: str, value: str) -> str:
        return _b64encode(_hmac(self._secret, label, value))

    def csrf_token(self, session_id: str) -> str:
        return _b64encode(_hmac(self._secret, "csrf", session_id))

    def encrypt(self, plaintext: str, *, context: str) -> str:
        nonce = secrets.token_bytes(16)
        raw = plaintext.encode()
        ciphertext = bytes(
            byte ^ stream
            for byte, stream in zip(raw, self._keystream(nonce, context, len(raw)), strict=True)
        )
        tag = self._tag(nonce, context, ciphertext)
        return ".".join(("v1", _b64encode(nonce), _b64encode(ciphertext), _b64encode(tag)))

    def decrypt(self, token: str | None, *, context: str) -> str | None:
        if not token:
            return None
        try:
            version, nonce_raw, ciphertext_raw, tag_raw = token.split(".", 3)
            if version != "v1":
                return None
            nonce, ciphertext, tag = (
                _b64decode(nonce_raw),
                _b64decode(ciphertext_raw),
                _b64decode(tag_raw),
            )
        except (ValueError, TypeError):
            return None
        if not hmac.compare_digest(tag, self._tag(nonce, context, ciphertext)):
            return None
        raw = bytes(
            byte ^ stream
            for byte, stream in zip(
                ciphertext, self._keystream(nonce, context, len(ciphertext)), strict=True
            )
        )
        try:
            return raw.decode()
        except UnicodeDecodeError:
            return None

    def _keystream(self, nonce: bytes, context: str, length: int) -> bytes:
        blocks: list[bytes] = []
        counter = 0
        while sum(len(block) for block in blocks) < length:
            blocks.append(
                hmac.new(
                    self._enc_key,
                    nonce + b":" + context.encode() + b":" + counter.to_bytes(4, "big"),
                    hashlib.sha256,
                ).digest()
            )
            counter += 1
        return b"".join(blocks)[:length]

    def _tag(self, nonce: bytes, context: str, ciphertext: bytes) -> bytes:
        return hmac.new(
            self._mac_key,
            b"v1:" + nonce + b":" + context.encode() + b":" + ciphertext,
            hashlib.sha256,
        ).digest()


def device_label_from_user_agent(user_agent: str) -> str:
    """Rótulo grosseiro do dispositivo (navegador + sistema), sem fingerprint."""
    ua = (user_agent or "")[:512]
    browser = next((name for token, name in (
        ("Edg/", "Edge"), ("OPR/", "Opera"), ("Firefox/", "Firefox"),
        ("Chrome/", "Chrome"), ("Safari/", "Safari"),
    ) if token in ua), "Navegador")
    system = next((name for token, name in (
        ("Windows", "Windows"), ("Android", "Android"),
        ("iPhone", "iPhone"), ("iPad", "iPad"),
        ("Macintosh", "macOS"), ("Linux", "Linux"),
    ) if token in ua), "")
    return f"{browser} · {system}" if system else browser


@dataclass
class PanelSession:
    """Estado server-side de um login no painel."""

    session_id: str
    user_id: str
    access_token: str = field(repr=False)
    expires_at: int = 0
    profile: str = ""  # RBAC do login usuário/senha do time
    csrf_token: str = field(default_factory=lambda: secrets.token_urlsafe(32), repr=False)
    username: str = ""
    global_name: str | None = None
    avatar: str | None = None
    discriminator: str | None = None
    issued_at: int = 0
    last_seen_at: int = 0
    access_token_expires_at: int = 0
    refresh_token: str = field(default="", repr=False)
    scopes: tuple[str, ...] = ()
    device_label: str = ""
    user_agent: str = ""
    ip_hash: str = field(default="", repr=False)

    @property
    def user(self) -> DiscordUser:
        return DiscordUser(
            id=self.user_id,
            username=self.username,
            global_name=self.global_name,
            avatar=self.avatar,
            discriminator=self.discriminator,
        )

    def is_expired(self, now: int) -> bool:
        return now >= self.expires_at

    def access_token_expired(self, now: int, *, skew_seconds: int = 60) -> bool:
        return bool(self.access_token_expires_at) and (
            now + skew_seconds >= self.access_token_expires_at
        )

    def check_csrf(self, presented: str | None) -> bool:
        return bool(presented) and hmac.compare_digest(presented, self.csrf_token)


class PanelSessionStore:
    """Repository das sessões do painel (persistente ou em memória).

    Com ``repository`` (``panel_sessions`` do backend escolhido) e
    ``secret``, a sessão sobrevive a reinícios do painel e a validade rola
    a cada uso. Sem repository, é o store em memória de antes (sessões do
    login usuário/senha do time, que seguem curtas e só no processo).
    """

    def __init__(
        self,
        repository: Any = None,
        *,
        secret: str = "",
        ttl_seconds: int = DEFAULT_SESSION_TTL_SECONDS,
        user_repository: Any = None,
    ) -> None:
        if repository is not None and not secret:
            raise ValueError(
                "sessão persistente exige o segredo de sessão para hash/criptografia."
            )
        if ttl_seconds <= 0:
            raise ValueError("TTL da sessão deve ser positivo.")
        self._repository = repository
        self._users = user_repository
        self._cipher = SessionTokenCipher(secret) if secret else None
        self.ttl_seconds = ttl_seconds
        self._sessions: dict[str, PanelSession] = {}
        self._lock = threading.Lock()

    @property
    def persistent(self) -> bool:
        return self._repository is not None

    # --- criação / leitura -------------------------------------------------
    def create(
        self,
        *,
        session_id: str,
        user_id: str,
        access_token: str,
        expires_at: int,
        user: DiscordUser | None = None,
        issued_at: int = 0,
        refresh_token: str = "",
        access_token_expires_at: int = 0,
        scopes: tuple[str, ...] = (),
        user_agent: str = "",
        ip_address: str = "",
    ) -> PanelSession:
        now = issued_at or int(time.time())
        session = PanelSession(
            session_id=session_id,
            user_id=user_id,
            access_token=access_token,
            expires_at=expires_at,
            username=user.username if user else "",
            global_name=user.global_name if user else None,
            avatar=user.avatar if user else None,
            discriminator=user.discriminator if user else None,
            issued_at=now,
            last_seen_at=now,
            access_token_expires_at=access_token_expires_at,
            refresh_token=refresh_token,
            scopes=tuple(scopes),
            device_label=device_label_from_user_agent(user_agent) if user_agent else "",
            user_agent=(user_agent or "")[:512],
            ip_hash=self._hash_ip(ip_address),
        )
        if self._cipher is not None:
            # CSRF determinístico por sessão: igual após reiniciar o painel.
            session.csrf_token = self._cipher.csrf_token(session_id)
        self.save(session)
        if user is not None:
            self._upsert_user(user, now)
        return session

    def get(self, session_id: str, *, now: int | None = None) -> PanelSession | None:
        current = int(time.time()) if now is None else now
        if self._repository is None:
            with self._lock:
                session = self._sessions.get(session_id)
                if session is None:
                    return None
                if session.is_expired(current):
                    del self._sessions[session_id]
                    return None
                return session
        record = self._repository.get(self._session_hash(session_id))
        if record is None:
            return None
        if current >= _epoch(record.expires_at):
            # Expirou: perde o acesso; só a sessão é apagada.
            self._repository.delete(record.id)
            return None
        session = self._from_record(session_id, record)
        if session is None:
            self._repository.delete(record.id)
            return None
        return session

    def save(self, session: PanelSession) -> None:
        if self._repository is None:
            with self._lock:
                self._sessions[session.session_id] = session
            return
        self._repository.save(self._to_record(session))

    def delete(self, session_id: str) -> bool:
        if self._repository is None:
            with self._lock:
                return self._sessions.pop(session_id, None) is not None
        return bool(self._repository.delete(self._session_hash(session_id)))

    def _hash_ip(self, ip_address: str) -> str:
        ip = (ip_address or "").strip()
        if not ip:
            return ""
        if self._cipher is not None:
            return self._cipher.hash_value("session-ip", ip)
        return hashlib.sha256(f"sophia-session-ip:{ip}".encode()).hexdigest()

    # --- gerenciamento de sessões (listar / revogar) -------------------------
    def _ref_for_hash(self, session_hash: str) -> str:
        """Referência opaca e estável da sessão para o front (não é o id)."""
        if self._cipher is not None:
            return self._cipher.hash_value("session-ref", session_hash)[:32]
        return hashlib.sha256(f"sophia-session-ref:{session_hash}".encode()).hexdigest()[:32]

    def _summary(self, *, ref: str, user_id: str, issued_at: int,
                 last_seen_at: int, expires_at: int, device_label: str,
                 user_agent: str, current: bool) -> dict[str, Any]:
        return {
            "id": ref,
            "user_id": user_id,
            "current": current,
            "device_label": device_label or "Dispositivo desconhecido",
            "user_agent": user_agent,
            "issued_at": issued_at,
            "last_seen_at": last_seen_at,
            "expires_at": expires_at,
            "rolling_ttl_seconds": self.ttl_seconds,
            "persistent": self.persistent,
        }

    def list_for_user(self, user_id: str, *, current_session_id: str = "",
                      now: int | None = None) -> list[dict[str, Any]]:
        """Sessões ativas do usuário (expiradas são apagadas, não listadas)."""
        current = int(time.time()) if now is None else now
        self.purge_expired(now=current)
        summaries: list[dict[str, Any]] = []
        if self._repository is None:
            with self._lock:
                sessions = [s for s in self._sessions.values()
                            if s.user_id == str(user_id)]
            for session in sessions:
                summaries.append(self._summary(
                    ref=self._ref_for_hash(session.session_id),
                    user_id=session.user_id, issued_at=session.issued_at,
                    last_seen_at=session.last_seen_at,
                    expires_at=session.expires_at,
                    device_label=session.device_label,
                    user_agent=session.user_agent,
                    current=session.session_id == current_session_id))
        else:
            current_hash = (self._session_hash(current_session_id)
                            if current_session_id else "")
            for record in self._repository.list_all():
                if record.user_id != str(user_id):
                    continue
                summaries.append(self._summary(
                    ref=self._ref_for_hash(record.id),
                    user_id=record.user_id,
                    issued_at=_epoch(record.issued_at),
                    last_seen_at=_epoch(record.last_seen_at),
                    expires_at=_epoch(record.expires_at),
                    device_label=record.device_label,
                    user_agent=record.user_agent,
                    current=record.id == current_hash))
        summaries.sort(key=lambda item: item["last_seen_at"], reverse=True)
        return summaries

    def revoke_ref(self, user_id: str, ref: str, *,
                   current_session_id: str = "",
                   now: int | None = None) -> dict[str, Any] | None:
        """Revoga uma sessão do usuário pela referência opaca.

        Devolve ``{"revoked": True, "current": bool}`` ou ``None`` se a
        referência não é de sessão ativa deste usuário (404 no chamador,
        sem vazar existência de sessão de outra pessoa).
        """
        for summary in self.list_for_user(
                user_id, current_session_id=current_session_id, now=now):
            if not hmac.compare_digest(summary["id"], ref or ""):
                continue
            if self._repository is None:
                with self._lock:
                    target = next(
                        (sid for sid, s in self._sessions.items()
                         if s.user_id == str(user_id)
                         and self._ref_for_hash(sid) == ref), None)
                    if target is None:
                        return None
                    del self._sessions[target]
            else:
                record = next(
                    (r for r in self._repository.list_all()
                     if r.user_id == str(user_id)
                     and self._ref_for_hash(r.id) == ref), None)
                if record is None or not self._repository.delete(record.id):
                    return None
            return {"revoked": True, "current": bool(summary["current"]),
                    "id": ref}
        return None

    def revoke_all(self, user_id: str, *, keep_session_id: str = "",
                   now: int | None = None) -> dict[str, Any]:
        """Encerra todas as sessões do usuário (opcionalmente mantém a atual)."""
        summaries = self.list_for_user(
            user_id, current_session_id=keep_session_id, now=now)
        revoked = 0
        kept_current = False
        for summary in summaries:
            if keep_session_id and summary["current"]:
                kept_current = True
                continue
            if self.revoke_ref(user_id, summary["id"],
                               current_session_id=keep_session_id, now=now):
                revoked += 1
        return {"revoked": revoked, "kept_current": kept_current,
                "active": len(self.list_for_user(
                    user_id, current_session_id=keep_session_id, now=now))}

    # --- validade rolante ----------------------------------------------------
    def roll(self, session: PanelSession, *, now: int) -> bool:
        """Rola a expiração para ``now + TTL``; True se regravou o registro."""
        new_expiry = now + self.ttl_seconds
        if (
            session.last_seen_at
            and now - session.last_seen_at < ROLL_THROTTLE_SECONDS
            and session.expires_at >= new_expiry - ROLL_THROTTLE_SECONDS
        ):
            return False
        session.last_seen_at = now
        session.expires_at = max(session.expires_at, new_expiry)
        self.save(session)
        return True

    def purge_expired(self, *, now: int) -> int:
        """Apaga sessões expiradas (Mongo também tem TTL; JSON/SQL, não)."""
        if self._repository is None:
            with self._lock:
                expired = [sid for sid, s in self._sessions.items() if s.is_expired(now)]
                for sid in expired:
                    del self._sessions[sid]
                return len(expired)
        removed = 0
        for record in self._repository.list_all():
            if now >= _epoch(record.expires_at) and self._repository.delete(record.id):
                removed += 1
        return removed

    # --- conversão registro ↔ sessão ---------------------------------------
    def _session_hash(self, session_id: str) -> str:
        assert self._cipher is not None
        return self._cipher.hash_value("session-id", session_id)

    def _to_record(self, session: PanelSession) -> PanelSessionRecord:
        assert self._cipher is not None
        session_hash = self._session_hash(session.session_id)
        return PanelSessionRecord(
            session_id_hash=session_hash,
            user_id=session.user_id,
            issued_at=_iso(session.issued_at or session.last_seen_at),
            expires_at=_iso(session.expires_at),
            csrf_token_hash=self._cipher.hash_value("csrf-hash", session.csrf_token),
            access_token_ciphertext=(
                self._cipher.encrypt(
                    session.access_token, context=f"{session_hash}:access"
                )
                if session.access_token
                else None
            ),
            username=session.username,
            global_name=session.global_name,
            avatar=session.avatar,
            discriminator=session.discriminator,
            last_seen_at=_iso(session.last_seen_at) if session.last_seen_at else None,
            access_token_expires_at=(
                _iso(session.access_token_expires_at)
                if session.access_token_expires_at
                else None
            ),
            refresh_token_ciphertext=(
                self._cipher.encrypt(
                    session.refresh_token, context=f"{session_hash}:refresh"
                )
                if session.refresh_token
                else None
            ),
            scopes=session.scopes,
            device_label=session.device_label,
            user_agent=session.user_agent,
            ip_hash=session.ip_hash,
        )

    def _from_record(
        self, session_id: str, record: PanelSessionRecord
    ) -> PanelSession | None:
        assert self._cipher is not None
        csrf_token = self._cipher.csrf_token(session_id)
        if record.csrf_token_hash and not hmac.compare_digest(
            record.csrf_token_hash, self._cipher.hash_value("csrf-hash", csrf_token)
        ):
            return None
        access_token = self._cipher.decrypt(
            record.access_token_ciphertext, context=f"{record.id}:access"
        )
        refresh_token = self._cipher.decrypt(
            record.refresh_token_ciphertext, context=f"{record.id}:refresh"
        )
        if record.access_token_ciphertext and access_token is None:
            return None
        if record.refresh_token_ciphertext and refresh_token is None:
            return None
        return PanelSession(
            session_id=session_id,
            user_id=record.user_id,
            access_token=access_token or "",
            expires_at=_epoch(record.expires_at),
            csrf_token=csrf_token,
            username=record.username,
            global_name=record.global_name,
            avatar=record.avatar,
            discriminator=record.discriminator,
            issued_at=_epoch(record.issued_at),
            last_seen_at=_epoch(record.last_seen_at),
            access_token_expires_at=_epoch(record.access_token_expires_at),
            refresh_token=refresh_token or "",
            scopes=tuple(record.scopes),
            device_label=record.device_label,
            user_agent=record.user_agent,
            ip_hash=record.ip_hash,
        )

    def _upsert_user(self, user: DiscordUser, now: int) -> None:
        if self._users is None:
            return
        existing = self._users.get(user.id)
        self._users.save(
            DiscordUserRecord(
                user_id=user.id,
                username=user.username,
                global_name=user.global_name,
                avatar=user.avatar,
                first_login_at=existing.first_login_at if existing else _iso(now),
                last_login_at=_iso(now),
            )
        )

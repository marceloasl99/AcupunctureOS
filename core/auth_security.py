"""Segurança de login: 2FA (TOTP RFC 6238) e rate limit sem dependências extras.

- TOTP puro (HMAC-SHA1, janela 30s, tolerância ±1 passo) compatível com
  Google Authenticator, Authy, 1Password, Bitwarden etc.
- Segredo e hashes dos códigos de recuperação armazenados em core.Setting
  (sensivel=True) para single-tenant.
- Rate limit no POST de /accounts/login/: 5 falhas em 15 min por IP+usuário
  bloqueiam temporariamente novas tentativas via Django cache.
"""

import base64
import hashlib
import hmac
import json
import secrets
import struct
import time

from django.core.cache import cache
from django.http import HttpResponse
from django.shortcuts import redirect
from django.urls import reverse

from .models import Setting

RATE_MAX_TENTATIVAS = 5
RATE_JANELA_SEG = 15 * 60
SESSION_2FA_KEY = "acuos_2fa_ok"


# ---------------- TOTP (RFC 6238) ----------------

def gerar_segredo_totp() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def _b32_decode(secret: str) -> bytes:
    s = (secret or "").strip().replace(" ", "").upper()
    pad = (-len(s)) % 8
    return base64.b32decode(s + "=" * pad)


def totp_codigo(secret: str, ts: int | None = None, step: int = 30, digits: int = 6) -> str:
    key = _b32_decode(secret)
    counter = int((ts if ts is not None else time.time()) // step)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code = (struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF) % (10 ** digits)
    return f"{code:0{digits}d}"


def verificar_totp(secret: str, codigo: str, window: int = 1) -> bool:
    c = "".join(ch for ch in (codigo or "") if ch.isdigit())
    if len(c) != 6 or not secret:
        return False
    now = int(time.time())
    for delta in range(-window, window + 1):
        if hmac.compare_digest(totp_codigo(secret, ts=now + delta * 30), c):
            return True
    return False


def otpauth_uri(secret: str, usuario: str, emissor: str = "AcupunctureOS") -> str:
    from urllib.parse import quote

    label = quote(f"{emissor}:{usuario}")
    return f"otpauth://totp/{label}?secret={secret}&issuer={quote(emissor)}&digits=6&period=30"


def qr_svg(uri: str) -> str:
    import segno

    qr = segno.make(uri, error="m")
    return qr.svg_inline(scale=5, border=2)


# ---------------- Códigos de recuperação ----------------

def _hash_code(code: str) -> str:
    norm = "".join(ch for ch in (code or "").upper() if ch.isalnum())
    return hashlib.sha256(f"acuos-2fa|{norm}".encode()).hexdigest()


def gerar_codigos_recuperacao(qtd: int = 8) -> list[str]:
    return [f"{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}" for _ in range(qtd)]


def salvar_codigos_recuperacao(codigos: list[str]):
    hashes = [_hash_code(c) for c in codigos]
    Setting.set(
        "AUTH_2FA_RECOVERY",
        json.dumps(hashes),
        descricao="Hashes SHA-256 dos códigos de recuperação 2FA",
        sensivel=True,
    )


def consumir_codigo_recuperacao(codigo: str) -> bool:
    raw = Setting.get("AUTH_2FA_RECOVERY", "[]")
    try:
        hashes = json.loads(raw) if raw else []
    except json.JSONDecodeError:
        hashes = []
    alvo = _hash_code(codigo)
    if alvo in hashes:
        hashes.remove(alvo)
        Setting.set(
            "AUTH_2FA_RECOVERY",
            json.dumps(hashes),
            descricao="Hashes SHA-256 dos códigos de recuperação 2FA",
            sensivel=True,
        )
        return True
    return False


def twofa_ativo() -> bool:
    return Setting.get("AUTH_2FA_ATIVO", "0") == "1" and bool(Setting.get("AUTH_2FA_SECRET", ""))


def validar_codigo_2fa(codigo: str) -> bool:
    secret = Setting.get("AUTH_2FA_SECRET", "")
    if verificar_totp(secret, codigo):
        return True
    return consumir_codigo_recuperacao(codigo)


def qtd_codigos_restantes() -> int:
    try:
        return len(json.loads(Setting.get("AUTH_2FA_RECOVERY", "[]") or "[]"))
    except json.JSONDecodeError:
        return 0


# ---------------- Rate limit de login ----------------

def _client_ip(request) -> str:
    xff = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def _rate_key(request) -> str:
    user = (request.POST.get("username") or "").strip().lower()[:60]
    return f"login_fail:{_client_ip(request)}:{user}"


class LoginSecurityMiddleware:
    """Rate limit no login + gate obrigatório de 2FA quando ativado."""

    EXEMPT_PREFIXES = (
        "/accounts/login/",
        "/accounts/logout/",
        "/2fa/verificar/",
        "/static/",
        "/comunicacao/webhook/",
        "/financeiro/webhook/",
        "/prontuario/pre/",
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path

        # 1. Rate limit no POST de login
        if path == "/accounts/login/" and request.method == "POST":
            key = _rate_key(request)
            falhas = cache.get(key, 0)
            if falhas >= RATE_MAX_TENTATIVAS:
                return HttpResponse(
                    "Muitas tentativas de login. Aguarde 15 minutos e tente novamente.",
                    status=429,
                    content_type="text/plain; charset=utf-8",
                )
            response = self.get_response(request)
            if request.user.is_authenticated:
                cache.delete(key)
            else:
                cache.set(key, falhas + 1, RATE_JANELA_SEG)
            return response

        # 2. Challenge de 2FA para usuário autenticado quando 2FA está ativo
        if (
            request.user.is_authenticated
            and twofa_ativo()
            and not request.session.get(SESSION_2FA_KEY)
            and not any(path.startswith(p) for p in self.EXEMPT_PREFIXES)
        ):
            return redirect(f"{reverse('verificar_2fa')}?next={request.get_full_path()}")

        return self.get_response(request)

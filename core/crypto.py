"""Criptografia de dados sensíveis em repouso.

- Campos de modelo usam EncryptedCharField/EncryptedTextField/EncryptedJSONField
  (Fernet = AES-128-CBC + HMAC-SHA256) — transparently criptografa ao salvar
  e descriptografa ao ler.
- A chave mestra vem de ACUOS_DADOS_KEY (env) ou da Setting DADOS_CHAVE
  (gerada automaticamente no primeiro uso — ver `manage.py gerar_chaves`).
- telefone_idx é um índice cego (HMAC) que permite unicidade/busca exata
  sem expor o telefone em claro nem depender do ciphertext (Fernet é
  não-determinístico).
"""

import hashlib
import hmac
import json
import os

from cryptography.fernet import Fernet, InvalidToken
from django import forms
from django.db import models

from .models import Setting

_fernet = None


def _key_raw() -> bytes:
    key = os.environ.get("ACUOS_DADOS_KEY", "").strip()
    if not key:
        key = Setting.get("DADOS_CHAVE", "")
        if not key:
            key = Fernet.generate_key().decode()
            Setting.set(
                "DADOS_CHAVE",
                key,
                descricao="Chave mestra de criptografia dos dados (Fernet)",
                sensivel=True,
            )
    return key.encode() if isinstance(key, str) else key


def fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        _fernet = Fernet(_key_raw())
    return _fernet


def cifrar(texto: str) -> str:
    """Retorna token Fernet (base64) do texto. None/vazio passam direto."""
    if texto is None or texto == "":
        return texto
    return fernet().encrypt(texto.encode("utf-8")).decode("ascii")


def decifrar(token: str) -> str:
    """Inverso de cifrar. Se o valor não for um token válido (dado legado
    ainda não migrado), retorna o valor original — a migração de dados
    converte tudo para ciphertext."""
    if token is None or token == "":
        return token
    try:
        return fernet().decrypt(token.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError, UnicodeDecodeError):
        return token


def _idx_key() -> bytes:
    return hashlib.sha256(_key_raw() + b"|telefone-idx").digest()


def idx_telefone(telefone: str) -> str:
    """HMAC-SHA256 dos dígitos do telefone — índice cego determinístico."""
    digitos = "".join(c for c in (telefone or "") if c.isdigit())
    if not digitos:
        return ""
    return hmac.new(_idx_key(), digitos.encode(), hashlib.sha256).hexdigest()


class EncryptedFieldMixin:
    """Mixin: get_prep_value criptografa, from_db_value descriptografa."""

    def get_prep_value(self, value):
        if value is None or value == "":
            return value
        return cifrar(super().get_prep_value(value))

    def from_db_value(self, value, expression, connection):
        if value is None or value == "":
            return value
        return decifrar(value)


class EncryptedCharField(EncryptedFieldMixin, models.TextField):
    """CharField criptografado (coluna TEXT — ciphertext é maior que o original).

    Usa TextInput nos formulários para não renderizar <textarea> gigante.
    """

    def formfield(self, **kwargs):
        defaults = {"form_class": forms.CharField, "widget": forms.TextInput}
        defaults.update(kwargs)
        return models.Field.formfield(self, **defaults)


class EncryptedTextField(EncryptedFieldMixin, models.TextField):
    pass


class EncryptedJSONField(EncryptedFieldMixin, models.TextField):
    """JSONField criptografado: serializa para JSON, criptografa, guarda texto."""

    def to_python(self, value):
        if value is None or value in ("", {}):
            return value
        if isinstance(value, (dict, list)):
            return value
        if isinstance(value, str):
            try:
                return json.loads(decifrar(value))
            except (json.JSONDecodeError, TypeError):
                try:
                    return json.loads(value)  # JSON legado em claro
                except json.JSONDecodeError:
                    return value
        return value

    def from_db_value(self, value, expression, connection):
        return self.to_python(value)

    def get_prep_value(self, value):
        if value is None or value == "":
            return value
        if isinstance(value, str):
            # pode ser JSON cru (legado) ou já serializado — normaliza
            try:
                value = json.loads(value)
            except (json.JSONDecodeError, TypeError):
                pass
        s = json.dumps(value, ensure_ascii=False, default=str)
        return cifrar(s)

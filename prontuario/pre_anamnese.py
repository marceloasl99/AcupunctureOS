"""Pré-anamnese com link temporário assinado (expira em 24h).

Não cria site público permanente: cada link é assinado com TimestampSigner
vinculado a um paciente específico e expira automaticamente em 24h.
"""

from django.core.signing import BadSignature, SignatureExpired, TimestampSigner

SALT = "acuos-pre-anamnese-v1"
MAX_AGE_SEG = 24 * 60 * 60  # 24 horas


def gerar_token(patient_id: int) -> str:
    signer = TimestampSigner(salt=SALT)
    return signer.sign(str(patient_id))


def validar_token(token: str) -> tuple[int | None, str]:
    signer = TimestampSigner(salt=SALT)
    try:
        raw = signer.unsign(token, max_age=MAX_AGE_SEG)
        return int(raw), ""
    except SignatureExpired:
        return None, "expirado"
    except (BadSignature, ValueError):
        return None, "invalido"

"""Configuração fiscal do prestador (Settings FISCAL_* / EMAIL_*)."""

from core.models import Setting


def cfg(chave, default=""):
    return Setting.get(f"FISCAL_{chave}", default)


def prestador():
    """Dados do prestador (consultório) para documentos fiscais."""
    return {
        "nome": Setting.get("NOME_CONSULTORIO", "Consultório") or "Consultório",
        "documento": cfg("CNPJ_CPF", ""),
        "endereco": cfg("ENDERECO", ""),
        "inscricao": cfg("INSCRICAO_MUNICIPAL", ""),
        "email": cfg("EMAIL", ""),
        "telefone": cfg("TELEFONE", ""),
    }


def regime():
    return cfg("REGIME", "mei")


def aliquota_iss():
    try:
        return float(cfg("ALIQ_ISS", "2") or 2)
    except ValueError:
        return 2.0


def codigo_servico():
    return cfg("CODIGO_SERVICO", "")


def proximo_numero(prefixo_setting, prefixo_doc):
    """Incrementa e retorna o próximo número sequencial do documento."""
    atual = int(cfg(prefixo_setting, "0") or 0) + 1
    Setting.set(f"FISCAL_{prefixo_setting}", str(atual), descricao="Próximo número fiscal")
    return f"{prefixo_doc}-{atual:05d}"


def email_configurado():
    return bool(Setting.get("EMAIL_HOST", ""))


def enviar_email(destino, assunto, corpo, anexo_nome=None, anexo_bytes=None):
    """Envia e-mail com anexo usando SMTP configurado nos Ajustes fiscais.

    Retorna (ok, detalhe).
    """
    from django.core.mail import EmailMessage

    if not destino:
        return False, "Destinatário sem e-mail cadastrado"
    if not email_configurado():
        return False, "SMTP não configurado (Fiscal → Configuração)"

    msg = EmailMessage(
        assunto=assunto,
        body=corpo,
        from_email=Setting.get("EMAIL_FROM", "") or None,
    )
    msg.to = [destino]
    if anexo_bytes:
        msg.attach(anexo_nome or "documento.pdf", anexo_bytes, "application/pdf")
    try:
        msg.send(fail_silently=False)
        return True, "enviado"
    except Exception as e:  # noqa: BLE001
        return False, str(e)[:300]

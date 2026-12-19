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
    # O servidor sempre tem SMTP local (Postfix) disponível por padrão.
    return Setting.get("EMAIL_HOST", "172.18.0.1") not in ("", "off", "none")


def enviar_email(destino, assunto, corpo, anexo_nome=None, anexo_bytes=None):
    """Envia e-mail com anexo usando SMTP configurado nos Ajustes fiscais.

    Padrão: Postfix local do servidor (172.18.0.1:25). Para usar relay
    externo (Gmail etc.), preencha EMAIL_HOST/USER/PASSWORD nos Ajustes.

    Retorna (ok, detalhe).
    """
    from django.core.mail import EmailMessage, get_connection

    if not destino:
        return False, "Destinatário sem e-mail cadastrado"
    if not email_configurado():
        return False, "SMTP desativado (Fiscal → Configuração)"

    try:
        port = int(Setting.get("EMAIL_PORT", "25") or 25)
    except ValueError:
        port = 25

    conn = get_connection(
        host=Setting.get("EMAIL_HOST", "172.18.0.1"),
        port=port,
        username=Setting.get("EMAIL_HOST_USER", "") or None,
        password=Setting.get("EMAIL_HOST_PASSWORD", "") or None,
        use_tls=Setting.get("EMAIL_USE_TLS", "") == "1",
        fail_silently=False,
    )
    msg = EmailMessage(
        subject=assunto,
        body=corpo,
        from_email=Setting.get("EMAIL_FROM", "") or None,
        to=[destino],
        connection=conn,
    )
    if anexo_bytes:
        msg.attach(anexo_nome or "documento.pdf", anexo_bytes, "application/pdf")
    try:
        msg.send(fail_silently=False)
        return True, "enviado"
    except Exception as e:  # noqa: BLE001
        return False, str(e)[:300]

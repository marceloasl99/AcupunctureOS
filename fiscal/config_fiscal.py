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


def pix():
    """Dados PIX do prestador para o QR Code do recibo."""
    return {
        "chave": cfg("PIX_CHAVE", ""),
        "nome": cfg("PIX_NOME", "") or Setting.get("NOME_CONSULTORIO", "Consultório"),
        "cidade": cfg("PIX_CIDADE", "") or "SAO PAULO",
        "banco": cfg("PIX_BANCO", ""),
    }


def _ascii(s, max_len=None):
    """Remove acentos e não-ASCII — BR Code exige payload ASCII."""
    import re
    import unicodedata

    t = unicodedata.normalize("NFKD", s or "")
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    t = re.sub(r"[^A-Za-z0-9 @.\-]", "", t)
    return t[:max_len] if max_len else t


def pix_payload(valor):
    """Gera o payload EMV 'PIX Copia e Cola' (BR Code) com CRC16."""
    p = pix()
    if not p["chave"]:
        return ""

    def tlv(campo, valor_):
        v = valor_.encode("utf-8")
        return f"{campo}{len(v):02d}".encode() + v

    # Merchant Account Information (GUI br.gov.bcb.pix + chave)
    gui = b"br.gov.bcb.pix"
    sub = b"00" + f"{len(gui):02d}".encode() + gui
    chave_b = _ascii(p["chave"]).encode("utf-8")
    sub += b"01" + f"{len(chave_b):02d}".encode() + chave_b
    mai = b"26" + f"{len(sub):02d}".encode() + sub

    nome_b = _ascii(p["nome"], 25).encode("utf-8")
    cid_b = _ascii(p["cidade"], 15).upper().encode("utf-8")

    # campo 62: dados do QR (informação adicional fixa)
    txid = b"***"
    sub62 = b"05" + f"{len(txid):02d}".encode() + txid
    campo62 = b"62" + f"{len(sub62):02d}".encode() + sub62

    valor_b = f"{float(valor):.2f}".encode() if valor else b""
    campos = [
        tlv("00", "01"),
        mai,
        tlv("52", "0000"),
        tlv("53", "986"),
    ]
    if valor_b:
        campos.append(tlv("54", valor_b.decode()))
    campos += [
        tlv("58", "BR"),
        b"59" + f"{len(nome_b):02d}".encode() + nome_b,
        b"60" + f"{len(cid_b):02d}".encode() + cid_b,
        campo62,
    ]
    payload = b"".join(campos) + b"6304"
    crc = _crc16(payload)
    return (payload + f"{crc:04X}".encode()).decode("ascii")


def _crc16(data: bytes) -> int:
    """CRC16-CCITT (0xFFFF) usado pelo padrão BR Code."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def email_configurado():
    # O servidor sempre tem SMTP local (Postfix) disponível por padrão.
    return Setting.get("EMAIL_HOST", "172.18.0.1") not in ("", "off", "none")


def enviar_email(destino, assunto, corpo, anexo_nome=None, anexo_bytes=None, content_type="application/pdf"):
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
        msg.attach(anexo_nome or "documento.pdf", anexo_bytes, content_type)
    try:
        msg.send(fail_silently=False)
        return True, "enviado"
    except Exception as e:  # noqa: BLE001
        return False, str(e)[:300]

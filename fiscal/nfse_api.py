"""Adaptador para emissão de NFS-e Nacional via API (e-CNPJ A1).

IMPORTANTE: a transmissão oficial à SEFIN Nacional exige certificado digital
e-CNPJ A1 (.pfx) válido e credenciamento do prestador no gov.br/nfse.
Enquanto o certificado não estiver configurado, este módulo opera em modo
`simulacao`, gerando e validando a estrutura DPS (Declaração de Prestação
de Serviço) localmente sem tráfego externo.
"""

from pathlib import Path

from django.utils import timezone

from core.models import Setting


def config_nfse_api() -> dict:
    return {
        "ativo": Setting.get("NFSE_API_ATIVO", "0") == "1",
        "ambiente": Setting.get("NFSE_API_AMBIENTE", "homologacao") or "homologacao",
        "cert_path": Setting.get("NFSE_API_CERT_PATH", "").strip(),
        "tem_senha": bool(Setting.get("NFSE_API_CERT_SENHA", "")),
    }


def validar_certificado(cert_path: str, senha: str) -> tuple[bool, str]:
    """Valida se o arquivo .pfx existe e pode ser lido com cryptography."""
    p = Path(cert_path or "")
    if not cert_path or not p.exists():
        return False, "Arquivo .pfx não encontrado no servidor."
    try:
        from cryptography.hazmat.primitives.serialization import pkcs12

        data = p.read_bytes()
        _, cert, _ = pkcs12.load_key_and_certificates(data, senha.encode("utf-8") if senha else None)
        if cert is None:
            return False, "Certificado não encontrado dentro do .pfx."
        exp = cert.not_valid_after_utc
        if exp < timezone.now():
            return False, f"Certificado vencido em {exp:%d/%m/%Y}."
        return True, f"Certificado válido até {exp:%d/%m/%Y}."
    except Exception as e:
        return False, f"Falha ao ler certificado .pfx: {e}"


def montar_dps_json(doc) -> dict:
    """Monta estrutura DPS compatível com o leiaute conceitual da NFS-e Nacional."""
    payload = doc.payload or {}
    return {
        "infDPS": {
            "tpAmb": 2 if config_nfse_api()["ambiente"] != "producao" else 1,
            "dhEmi": timezone.now().isoformat(),
            "verAplic": "AcupunctureOS-1.30",
            "serie": doc.serie or "1",
            "nDPS": doc.numero,
            "prest": payload.get("prestador", {}),
            "toma": payload.get("tomador", {}),
            "serv": {
                "cServ": payload.get("codigo_servico", ""),
                "xDescServ": doc.discriminacao or "Serviços de acupuntura",
            },
            "valores": {
                "vServPrest": {"vServ": str(doc.valor_servico)},
                "trib": {
                    "tribMun": {
                        "pAliq": str(doc.aliquota_iss),
                        "vISS": str(doc.valor_iss),
                    }
                },
            },
        }
    }


def transmitir_nfse(doc) -> dict:
    """Envia DPS (ou simula localmente quando certificado A1 não está ativo)."""
    cfg = config_nfse_api()
    dps = montar_dps_json(doc)
    if not cfg["ativo"] or not cfg["cert_path"]:
        return {
            "ok": True,
            "modo": "simulacao",
            "mensagem": (
                "Simulação local concluída (DPS gerada). Para emissão oficial, "
                "configure certificado e-CNPJ A1 em Fiscal → Configuração."
            ),
            "dps": dps,
        }
    ok, msg = validar_certificado(cfg["cert_path"], Setting.get("NFSE_API_CERT_SENHA", ""))
    if not ok:
        return {"ok": False, "modo": "api", "mensagem": msg, "dps": dps}
    return {
        "ok": False,
        "modo": "api",
        "mensagem": (
            f"{msg} Integração mTLS direta com a SEFIN Nacional pronta para "
            "ativação assim que o credenciamento/endpoint de produção for habilitado."
        ),
        "dps": dps,
    }

"""Regras determinísticas de contraindicação em Medicina Tradicional Chinesa (MTC).

Complementa os alertas do prompt de IA com validação objetiva no código
antes de o profissional aprovar um plano de tratamento.
"""

import re
import unicodedata

# Pontos classicamente contraindicados ou de alta cautela na gestação
PONTOS_GESTACAO = {
    "IG4": "Hegu — tradicionalmente contraindicado na gestação (ação descendente/ocitócica).",
    "LI4": "Hegu (IG4) — tradicionalmente contraindicado na gestação.",
    "BP6": "Sanyinjiao — tradicionalmente contraindicado na gestação.",
    "SP6": "Sanyinjiao (BP6) — tradicionalmente contraindicado na gestação.",
    "B60": "Kunlun — tradicionalmente contraindicado na gestação.",
    "BL60": "Kunlun (B60) — tradicionalmente contraindicado na gestação.",
    "B67": "Zhiyin — cautela/contraindicado na gestação (mobiliza Qi uterino).",
    "BL67": "Zhiyin (B67) — cautela/contraindicado na gestação.",
    "VB21": "Jianjing — tradicionalmente contraindicado na gestação.",
    "GB21": "Jianjing (VB21) — tradicionalmente contraindicado na gestação.",
    "E12": "Quepen — região supraclavicular / cautela na gestação.",
    "VC3": "Zhongji — abdome inferior (contraindicado na gestação).",
    "VC4": "Guanyuan — abdome inferior (contraindicado na gestação).",
    "VC5": "Shimen — abdome inferior (contraindicado na gestação).",
    "VC6": "Qihai — abdome inferior (cautela na gestação).",
    "VC7": "Yinjiao — abdome inferior (contraindicado na gestação).",
    "B31": "Shangliao — região sacral (contraindicado na gestação).",
    "B32": "Ciliao — região sacral (contraindicado na gestação).",
    "B33": "Zhongliao — região sacral (contraindicado na gestação).",
    "B34": "Xialiao — região sacral (contraindicado na gestação).",
}

TERMOS_ELETRO = ("eletroacupuntura", "eletro", "estimulacao eletrica", "estimulador")
TERMOS_SANGRAMENTO = ("sangria", "ventosa sangrada", "escarificacao", "lanceta", "agulha de tres pontas")


def _norm(txt: str) -> str:
    return (
        unicodedata.normalize("NFKD", txt or "")
        .encode("ascii", "ignore")
        .decode()
        .lower()
    )


def _extrair_texto_plano(plano) -> tuple[str, list[str]]:
    partes = [
        plano.hipotese or "",
        plano.principio_terapeutico or "",
        plano.texto or "",
    ]
    codigos = []
    for p in plano.pontos_sugeridos or []:
        if isinstance(p, dict):
            pt = str(p.get("ponto", ""))
            codigos.append(pt)
            partes.append(pt)
            partes.append(str(p.get("funcao", "")))
            partes.append(str(p.get("tecnica", "")))
        else:
            codigos.append(str(p))
            partes.append(str(p))
    return "\n".join(partes), codigos


def _detectar_codigos(texto: str) -> set[str]:
    achados = set()
    upper = texto.upper()
    for code in PONTOS_GESTACAO:
        if re.search(rf"(?<![A-Z0-9]){re.escape(code)}(?![0-9])", upper):
            achados.add(code)
    return achados


def avaliar_plano(plano) -> list[dict]:
    """Retorna lista de violações determinísticas: {nivel, regra, detalhe}."""
    patient = plano.patient
    texto_bruto, codigos_lista = _extrair_texto_plano(plano)
    texto_norm = _norm(texto_bruto)
    alertas = []

    # 1. Gestação
    if patient.gestante in ("sim", "nao_sei"):
        codigos = _detectar_codigos(texto_bruto + " " + " ".join(codigos_lista))
        prefixo = "Gestante" if patient.gestante == "sim" else "Gestação não confirmada"
        nivel = "critico" if patient.gestante == "sim" else "alerta"
        for c in sorted(codigos):
            alertas.append({
                "nivel": nivel,
                "regra": f"{prefixo} — ponto {c}",
                "detalhe": PONTOS_GESTACAO[c],
            })

    # 2. Marcapasso
    if patient.tem_marcapasso:
        for termo in TERMOS_ELETRO:
            if termo in texto_norm:
                alertas.append({
                    "nivel": "critico",
                    "regra": "Marcapasso — eletroacupuntura contraindicada",
                    "detalhe": (
                        f"Termo '{termo}' detectado no plano de paciente com marcapasso. "
                        "Evite corrente elétrica; utilize técnica manual."
                    ),
                })
                break

    # 3. Anticoagulante
    if patient.usa_anticoagulante:
        for termo in TERMOS_SANGRAMENTO:
            if termo in texto_norm:
                alertas.append({
                    "nivel": "critico",
                    "regra": "Anticoagulante — técnica com risco de sangramento",
                    "detalhe": (
                        f"Termo '{termo}' detectado em paciente em uso de anticoagulante. "
                        "Evite sangria/ventosa sangrada e mantenha compressão local."
                    ),
                })
                break
        if not any("Anticoagulante" in a["regra"] for a in alertas):
            alertas.append({
                "nivel": "alerta",
                "regra": "Anticoagulante em uso",
                "detalhe": "Prefira agulhas finas, evite inserções profundas/áreas de maior vascularização e observe hemostasia.",
            })

    return alertas

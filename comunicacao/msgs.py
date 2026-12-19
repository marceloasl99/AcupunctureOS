"""Templates de mensagem do WhatsApp configuráveis em Ajustes.

Placeholders: {nome} {data} {hora} {clinica} {assinatura} {link}
"""

from core.models import Setting

TIPOS = [
    ("confirmacao", "Confirmação de agendamento", "MSG_CONFIRMACAO"),
    ("lembrete", "Lembrete de consulta", "MSG_LEMBRETE"),
    ("retorno", "Convite de retorno", "MSG_RETORNO"),
    ("pagamento", "Cobrança/pagamento", "MSG_PAGAMENTO"),
]

DEFAULTS = {
    "MSG_CONFIRMACAO": (
        "Olá {nome}! Sua consulta está confirmada para {data} às {hora}. "
        "Qualquer imprevisto, me avise por aqui. {assinatura}"
    ),
    "MSG_LEMBRETE": (
        "Olá {nome}! Lembrete: sua consulta é {data} às {hora}. "
        "Chegue com alguns minutos de antecedência. {assinatura}"
    ),
    "MSG_RETORNO": (
        "Olá {nome}! Como você está se sentindo? Se quiser agendar uma nova "
        "sessão, é só me chamar por aqui. {assinatura}"
    ),
    "MSG_PAGAMENTO": (
        "Olá {nome}! Segue o link para pagamento da sua sessão: {link} "
        "— {clinica} {assinatura}"
    ),
}


def render(chave: str, patient=None, appointment=None, link: str = "") -> str:
    """Renderiza um template de mensagem com dados do paciente/agendamento."""
    texto = Setting.get(chave) or DEFAULTS.get(chave, "")
    nome = patient.nome.split()[0] if patient else ""
    clinica = Setting.get("NOME_CONSULTORIO") or Setting.get("WHATSAPP_NOME") or ""
    assinatura = Setting.get("MSG_ASSINATURA") or clinica
    data = appointment.inicio.strftime("%d/%m/%Y") if appointment else ""
    hora = appointment.inicio.strftime("%H:%M") if appointment else ""
    # mantém o placeholder quando não há valor (útil no preview de Ajustes)
    for ph, val in (
        ("{nome}", nome), ("{data}", data), ("{hora}", hora),
        ("{clinica}", clinica), ("{assinatura}", assinatura), ("{link}", link),
    ):
        if val:
            texto = texto.replace(ph, val)
    return texto


def wa_link(patient, texto: str = "") -> str:
    """Gera link wa.me com mensagem pré-preenchida para o paciente."""
    from urllib.parse import quote

    numero = "".join(c for c in patient.telefone if c.isdigit())
    if numero.startswith("0"):
        numero = numero[1:]
    if not numero.startswith("55"):
        numero = f"55{numero}"
    return f"https://wa.me/{numero}?text={quote(texto)}"


def template_para_tipo(tipo: str) -> str:
    """Retorna a chave de Setting correspondente ao tipo de mensagem."""
    for t, _, chave in TIPOS:
        if t == tipo:
            return chave
    return ""

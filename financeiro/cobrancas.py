"""Geração automática de links de pagamento via API dos gateways.

Gateway ativo e credenciais ficam em Ajustes → 💳 Pagamentos:
  COBRANCA_GATEWAY  = mercadopago | asaas | stripe
  ASAAS_API_KEY     = chave da conta Asaas ($aact_...)
  ASAAS_SANDBOX     = "1" usa api-sandbox.asaas.com (testes)
  MP_ACCESS_TOKEN   = access token do Mercado Pago
  STRIPE_SECRET_KEY = sk_live_.../sk_test_... do Stripe

Cada chamada cria um link hospedado no gateway (checkout) — o paciente
escolhe a forma de pagar (cartão, Pix, boleto conforme o gateway) e o
valor já sai com a descrição da consulta.
"""

import logging
from decimal import Decimal, InvalidOperation

import httpx
from django.utils import timezone

from core.models import Setting

log = logging.getLogger(__name__)

TIMEOUT = 20


class ErroCobranca(Exception):
    """Erro amigável para exibir ao usuário."""


GATEWAYS = {
    "mercadopago": "Mercado Pago",
    "asaas": "Asaas",
    "stripe": "Stripe",
}


def gateway_configurado() -> str:
    gw = (Setting.get("COBRANCA_GATEWAY", "") or "mercadopago").strip().lower()
    return gw if gw in GATEWAYS else "mercadopago"


def gateway_sigiloso(gw: str) -> str:
    """Retorna nome do gateway ou '' se faltar credencial."""
    if gw == "asaas" and Setting.get("ASAAS_API_KEY", ""):
        return "Asaas"
    if gw == "mercadopago" and Setting.get("MP_ACCESS_TOKEN", ""):
        return "Mercado Pago"
    if gw == "stripe" and Setting.get("STRIPE_SECRET_KEY", ""):
        return "Stripe"
    return ""


def _valor_str(valor) -> str:
    try:
        v = Decimal(str(valor)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        raise ErroCobranca("Valor inválido para cobrança.")
    if v <= 0:
        raise ErroCobranca("Valor do atendimento não definido — preencha antes de gerar o link.")
    return f"{v:.2f}".replace(".", ",")


def _descricao(appointment) -> str:
    p = appointment.patient
    nome = p.nome if p else (appointment.nome_paciente_livre or "Paciente")
    data = appointment.inicio.strftime("%d/%m/%Y %H:%M") if appointment.inicio else ""
    return f"Consulta de acupuntura — {nome} ({data})"[:200]


def _asaas_customer_id(patient) -> str:
    """Cria/recupera o customer no Asaas e guarda o id no paciente."""
    if getattr(patient, "cobranca_customer_id", ""):
        return patient.cobranca_customer_id
    base = _asaas_base()
    body = {"name": patient.nome}
    doc = "".join(c for c in (patient.documento or "") if c.isdigit())
    if doc:
        body["cpfCnpj"] = doc
    email = "".join(c for c in (patient.email or "") if c not in " ")
    if email and "@" in email:
        body["email"] = email
    r = httpx.post(f"{base}/v3/customers", json=body,
                   headers={"access_token": Setting.get("ASAAS_API_KEY", "")},
                   timeout=TIMEOUT)
    if r.status_code >= 400:
        raise ErroCobranca(f"Asaas recusou o cliente: {r.text[:200]}")
    cid = r.json().get("id", "")
    if not cid:
        raise ErroCobranca("Asaas não retornou o id do cliente.")
    patient.cobranca_customer_id = cid
    patient.save(update_fields=["cobranca_customer_id"])
    return cid


def _asaas_base() -> str:
    return ("https://api-sandbox.asaas.com" if Setting.get("ASAAS_SANDBOX", "") == "1"
            else "https://api.asaas.com")


def _link_asaas(appointment, valor: Decimal) -> str:
    base = _asaas_base()
    headers = {"access_token": Setting.get("ASAAS_API_KEY", "")}
    body = {
        "customer": _asaas_customer_id(appointment.patient),
        "billingType": "UNDEFINED",  # cliente escolhe a forma na fatura
        "value": float(valor),
        "dueDate": (timezone.localdate() + timezone.timedelta(days=3)).isoformat(),
        "description": _descricao(appointment),
        "externalReference": f"appt-{appointment.pk}",
    }
    r = httpx.post(f"{base}/v3/payments", json=body, headers=headers, timeout=TIMEOUT)
    if r.status_code >= 400:
        raise ErroCobranca(f"Asaas recusou a cobrança: {r.text[:200]}")
    url = r.json().get("invoiceUrl") or r.json().get("bankSlipUrl") or ""
    if not url:
        raise ErroCobranca("Asaas não retornou o link de pagamento.")
    return url


def _link_mercadopago(appointment, valor: Decimal) -> str:
    token = Setting.get("MP_ACCESS_TOKEN", "")
    body = {
        "items": [{
            "title": _descricao(appointment),
            "quantity": 1,
            "unit_price": float(valor),
            "currency_id": "BRL",
        }],
        "external_reference": str(appointment.pk),
    }
    r = httpx.post(
        "https://api.mercadopago.com/checkout/preferences",
        json=body,
        headers={"Authorization": f"Bearer {token}"},
        timeout=TIMEOUT,
    )
    if r.status_code >= 400:
        raise ErroCobranca(f"Mercado Pago recusou: {r.text[:200]}")
    url = r.json().get("init_point") or r.json().get("sandbox_init_point") or ""
    if not url:
        raise ErroCobranca("Mercado Pago não retornou o link de checkout.")
    return url


def _link_stripe(appointment, valor: Decimal) -> str:
    chave = Setting.get("STRIPE_SECRET_KEY", "")
    cents = int((valor * 100).quantize(Decimal("1")))
    body = {
        "line_items[0][price_data][currency]": "brl",
        "line_items[0][price_data][unit_amount]": str(cents),
        "line_items[0][price_data][product_data][name]": _descricao(appointment),
        "line_items[0][quantity]": "1",
        "metadata[appointment]": str(appointment.pk),
    }
    r = httpx.post(
        "https://api.stripe.com/v1/payment_links",
        data=body,
        headers={"Authorization": f"Bearer {chave}"},
        timeout=TIMEOUT,
    )
    if r.status_code >= 400:
        raise ErroCobranca(f"Stripe recusou: {r.text[:200]}")
    url = r.json().get("url", "")
    if not url:
        raise ErroCobranca("Stripe não retornou o link de pagamento.")
    return url


def gerar_link(appointment) -> dict:
    """Gera o link de pagamento do atendimento no gateway configurado.

    Retorna {"url": ..., "gateway": "Asaas"} ou levanta ErroCobranca.
    """
    gw = gateway_configurado()
    nome = gateway_sigiloso(gw)
    if not nome:
        chaves = {
            "asaas": "ASAAS_API_KEY", "mercadopago": "MP_ACCESS_TOKEN",
            "stripe": "STRIPE_SECRET_KEY",
        }
        raise ErroCobranca(
            f"Gateway '{GATEWAYS[gw]}' sem credencial — configure a chave "
            f"{chaves[gw]} em Ajustes → 💳 Pagamentos."
        )
    valor = appointment.valor
    if valor is None and appointment.pacote_id and appointment.paciente:
        pass  # valor nulo → ErroCobranca abaixo
    if valor is None:
        raise ErroCobranca(
            "Este atendimento não tem valor — preencha o campo 'valor' "
            "no agendamento antes de gerar o link."
        )
    valor = Decimal(str(valor))
    _valor_str(valor)  # valida > 0
    if not appointment.patient_id:
        raise ErroCobranca("Agendamento sem paciente vinculado — necessário para a cobrança.")

    try:
        if gw == "asaas":
            url = _link_asaas(appointment, valor)
        elif gw == "stripe":
            url = _link_stripe(appointment, valor)
        else:
            url = _link_mercadopago(appointment, valor)
    except httpx.HTTPError as e:
        log.exception("Falha de rede ao gerar link de cobrança")
        raise ErroCobranca(f"Falha de comunicação com {nome}: {e}")
    return {"url": url, "gateway": nome, "valor": str(valor)}

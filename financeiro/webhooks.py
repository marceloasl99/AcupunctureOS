"""Webhooks de confirmação de pagamento (Asaas, Mercado Pago, Stripe).

Segurança:
- Cada gateway valida o token/assinatura configurado em Setting:
  - Asaas: header `asaas-access-token` == `ASAAS_WEBHOOK_TOKEN`
  - Mercado Pago: query/header `x-webhook-token` ou `x-signature` validado com `MP_WEBHOOK_SECRET`
  - Stripe: header `Stripe-Signature` (HMAC-SHA256 t=<ts>,v1=<sig>) com `STRIPE_WEBHOOK_SECRET`
- Em modo local/teste, nunca processa payload sem segredo configurado (retorna 403).

Ao confirmar pagamento:
- Localiza o `Appointment` por `externalReference`/`external_reference`/`metadata.appointment`
  (formato `appt-<id>` ou `<id>`).
- Atualiza `Transaction` de entrada vinculada (`previsto` → `efetivado`) e grava `taxa` real
  quando informada, ou cria a transação de entrada efetivada caso ainda não exista.
"""

import hashlib
import hmac
import json
import logging
from decimal import Decimal, InvalidOperation

from django.http import JsonResponse
from django.utils import timezone

from agenda.models import Appointment
from core.models import Setting

from .models import Transaction

logger = logging.getLogger(__name__)


def _dec(val, default="0") -> Decimal:
    try:
        return Decimal(str(val)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError, TypeError):
        return Decimal(default)


def _extract_appt_id(raw_ref) -> int | None:
    if raw_ref is None:
        return None
    s = str(raw_ref).strip()
    if s.startswith("appt-"):
        s = s[5:]
    return int(s) if s.isdigit() else None


def _baixar_pagamento(appt_id: int, valor: Decimal, taxa: Decimal, metodo: str, ref_ext: str):
    appt = Appointment.objects.select_related("patient").filter(pk=appt_id).first()
    if not appt:
        return None, "agendamento_nao_encontrado"

    tx = Transaction.objects.filter(appointment=appt, tipo="entrada").order_by("-criado_em").first()
    if tx:
        if tx.status == "efetivado":
            return tx, "ja_efetivado"
        tx.status = "efetivado"
        if taxa > 0:
            tx.taxa = taxa
        if metodo in dict(Transaction.METODO_CHOICES):
            tx.metodo = metodo
        if valor > 0:
            tx.valor = valor
        obs = (tx.observacoes or "").strip()
        tx.observacoes = f"{obs}\n[webhook] {ref_ext}".strip()
        tx.save()
        return tx, "baixado"

    tx = Transaction.objects.create(
        tipo="entrada",
        categoria="sessao",
        descricao=f"Sessão {appt.inicio:%d/%m/%Y} — {appt.paciente_nome}",
        valor=valor if valor > 0 else (appt.valor or Decimal("0")),
        taxa=taxa,
        metodo=metodo if metodo in dict(Transaction.METODO_CHOICES) else "outro",
        status="efetivado",
        data=timezone.localdate(),
        patient=appt.patient,
        appointment=appt,
        observacoes=f"[webhook] {ref_ext}",
    )
    return tx, "criado_e_baixado"


def _verify_stripe(body: bytes, sig_header: str, secret: str) -> bool:
    if not secret or not sig_header:
        return False
    parts = dict(item.split("=", 1) for item in sig_header.split(",") if "=" in item)
    ts = parts.get("t", "")
    v1 = parts.get("v1", "")
    if not ts or not v1:
        return False
    signed = f"{ts}.".encode() + body
    expected = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, v1)


def _map_metodo_asaas(billing_type: str) -> str:
    bt = (billing_type or "").upper()
    if "PIX" in bt:
        return "pix"
    if "CREDIT" in bt:
        return "cartao_credito"
    if "DEBIT" in bt:
        return "cartao_debito"
    return "transferencia"


def processar_webhook(request, gateway: str) -> JsonResponse:
    gw = (gateway or "").lower().strip()
    if gw not in ("asaas", "mercadopago", "stripe"):
        return JsonResponse({"ok": False, "erro": "gateway_invalido"}, status=404)

    body = request.body or b""

    if gw == "asaas":
        secret = Setting.get("ASAAS_WEBHOOK_TOKEN", "").strip()
        token = request.headers.get("asaas-access-token", "")
        if not secret or not hmac.compare_digest(secret, token):
            return JsonResponse({"ok": False, "erro": "nao_autorizado"}, status=403)
    elif gw == "mercadopago":
        secret = Setting.get("MP_WEBHOOK_SECRET", "").strip()
        token = request.headers.get("x-webhook-token", "") or request.GET.get("token", "")
        if not secret or not hmac.compare_digest(secret, token):
            return JsonResponse({"ok": False, "erro": "nao_autorizado"}, status=403)
    elif gw == "stripe":
        secret = Setting.get("STRIPE_WEBHOOK_SECRET", "").strip()
        if not _verify_stripe(body, request.headers.get("Stripe-Signature", ""), secret):
            return JsonResponse({"ok": False, "erro": "assinatura_invalida"}, status=403)

    try:
        payload = json.loads(body.decode("utf-8"))
    except Exception:
        return JsonResponse({"ok": False, "erro": "json_invalido"}, status=400)

    appt_id = None
    valor = Decimal("0")
    taxa = Decimal("0")
    metodo = "outro"
    ref_ext = ""

    if gw == "asaas":
        event = payload.get("event", "")
        if event not in ("PAYMENT_RECEIVED", "PAYMENT_CONFIRMED"):
            return JsonResponse({"ok": True, "ignorado": event})
        pay = payload.get("payment") or {}
        appt_id = _extract_appt_id(pay.get("externalReference"))
        valor = _dec(pay.get("value"))
        net = pay.get("netValue")
        if net is not None:
            taxa = max(Decimal("0"), valor - _dec(net))
        metodo = _map_metodo_asaas(pay.get("billingType"))
        ref_ext = f"asaas:{pay.get('id', '')}"

    elif gw == "mercadopago":
        status = (payload.get("status") or (payload.get("data") or {}).get("status") or "").lower()
        if status not in ("approved", "accredited", "paid"):
            return JsonResponse({"ok": True, "ignorado": status})
        data_obj = payload.get("data") or payload
        appt_id = _extract_appt_id(data_obj.get("external_reference"))
        valor = _dec(data_obj.get("transaction_amount") or data_obj.get("amount"))
        taxa = _dec(data_obj.get("fee_amount") or 0)
        pm = (data_obj.get("payment_method_id") or "").lower()
        metodo = "pix" if "pix" in pm else "cartao_credito" if "credit" in pm else "cartao_debito" if "debit" in pm else "outro"
        ref_ext = f"mercadopago:{data_obj.get('id', '')}"

    elif gw == "stripe":
        etype = payload.get("type", "")
        if etype not in ("checkout.session.completed", "payment_intent.succeeded"):
            return JsonResponse({"ok": True, "ignorado": etype})
        obj = (payload.get("data") or {}).get("object") or {}
        appt_id = _extract_appt_id((obj.get("metadata") or {}).get("appointment"))
        cents = obj.get("amount_total") or obj.get("amount_received") or obj.get("amount") or 0
        valor = (_dec(cents) / Decimal("100")).quantize(Decimal("0.01"))
        metodo = "cartao_credito"
        ref_ext = f"stripe:{obj.get('id', '')}"

    if not appt_id:
        return JsonResponse({"ok": True, "ignorado": "sem_referencia_agendamento"})

    tx, resultado = _baixar_pagamento(appt_id, valor, taxa, metodo, ref_ext)
    logger.info("Webhook %s appt=%s resultado=%s tx=%s", gw, appt_id, resultado, tx.pk if tx else None)
    return JsonResponse({"ok": True, "resultado": resultado, "transaction_id": tx.pk if tx else None})

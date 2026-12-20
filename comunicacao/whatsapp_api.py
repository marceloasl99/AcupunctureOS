"""Integração WhatsApp Business Cloud API (oficial Meta — sem risco de ban).

Ativação: Ajustes → 💬 WhatsApp → "API oficial". Requer conta Meta Business
e número dedicado — o fluxo completo está documentado na Ajuda (#whatsapp-api).

Modelo de custo: só respondemos mensagens iniciadas pelo paciente — dentro da
janela de 24h tudo é gratuito. Nunca iniciamos conversa (não há envio proativo
por aqui; lembretes continuam saindo como links wa.me manuais).
"""

import hashlib
import hmac
import logging

import httpx
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.utils import timezone

from core.crypto import idx_telefone
from core.models import Setting

from .models import Message

logger = logging.getLogger(__name__)

GRAPH_VERSION = "v21.0"
GRAPH_BASE = f"https://graph.facebook.com/{GRAPH_VERSION}"


def _cfg() -> dict:
    return {
        "ativo": Setting.get("WHATSAPP_API_ATIVO", "0") == "1",
        "phone_number_id": Setting.get("WHATSAPP_PHONE_NUMBER_ID", "").strip(),
        "waba_id": Setting.get("WHATSAPP_WABA_ID", "").strip(),
        "token": Setting.get("WHATSAPP_ACCESS_TOKEN", "").strip(),
        "app_secret": Setting.get("WHATSAPP_APP_SECRET", "").strip(),
        "verify_token": Setting.get("WHATSAPP_VERIFY_TOKEN", "").strip(),
        "auto_reply": Setting.get("WHATSAPP_AUTO_REPLY", "").strip(),
    }


def configurado() -> bool:
    c = _cfg()
    return bool(c["ativo"] and c["phone_number_id"] and c["token"])


def _headers() -> dict:
    return {"Authorization": f"Bearer {_cfg()['token']}"}


def verify_signature(body: bytes, signature_header: str) -> bool:
    """Valida X-Hub-Signature-256 (HMAC-SHA256 do corpo com o App Secret)."""
    secret = _cfg()["app_secret"]
    if not secret or not signature_header.startswith("sha256="):
        return False
    esperado = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperado, signature_header[7:])


def webhook_verify(request) -> HttpResponse:
    """GET — handshake de verificação do webhook na Meta."""
    c = _cfg()
    if (
        request.GET.get("hub.mode") == "subscribe"
        and c["verify_token"]
        and request.GET.get("hub.verify_token") == c["verify_token"]
    ):
        return HttpResponse(request.GET.get("hub.challenge", ""), content_type="text/plain")
    return HttpResponseForbidden("verify_token inválido")


def _telefone_e164(digitos: str) -> str:
    """Garante prefixo 55 para o campo 'to' da Cloud API (só dígitos)."""
    d = "".join(c for c in digitos if c.isdigit())
    if d.startswith("55") and len(d) >= 12:
        return d
    if d.startswith("0"):
        d = d[1:]
    return "55" + d


def enviar_texto(digitos: str, texto: str) -> dict | None:
    """Envia mensagem de texto via Cloud API. Retorna a resposta da Meta ou None."""
    c = _cfg()
    if not (c["ativo"] and c["phone_number_id"] and c["token"]):
        return None
    try:
        r = httpx.post(
            f"{GRAPH_BASE}/{c['phone_number_id']}/messages",
            headers=_headers(),
            json={
                "messaging_product": "whatsapp",
                "to": _telefone_e164(digitos),
                "type": "text",
                "text": {"body": texto},
            },
            timeout=20,
        )
        if r.status_code >= 400:
            logger.warning("WhatsApp API erro %s: %s", r.status_code, r.text[:300])
            return None
        return r.json()
    except Exception as e:  # noqa: BLE001
        logger.warning("WhatsApp API falhou: %s", e)
        return None


def _paciente_por_telefone(digitos: str):
    """Casa o remetente com paciente.telefone_idx — tolera variação do DDI 55."""
    from pacientes.models import Patient

    cands = {digitos}
    if digitos.startswith("55") and len(digitos) in (12, 13):
        cands.add(digitos[2:])
    elif not digitos.startswith("55"):
        cands.add("55" + digitos)
    idxs = [i for i in (idx_telefone(d) for d in cands) if i]
    if not idxs:
        return None
    return Patient.objects.filter(telefone_idx__in=idxs).first()


def webhook_receive(request) -> JsonResponse:
    """POST — recebe mensagens do paciente. Sempre responde 200 p/ a Meta."""
    if not configurado():
        return JsonResponse({"status": "ignorado"})
    if not verify_signature(request.body, request.headers.get("X-Hub-Signature-256", "")):
        logger.warning("Webhook WhatsApp: assinatura inválida")
        return JsonResponse({"status": "assinatura_invalida"}, status=403)

    import json as _json

    try:
        payload = _json.loads(request.body)
    except Exception:  # noqa: BLE001
        return JsonResponse({"status": "payload_invalido"})

    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for msg in value.get("messages", []):
                _processar_mensagem(msg)
    return JsonResponse({"status": "ok"})


def _processar_mensagem(msg: dict):
    """Registra mensagem recebida e dispara resposta automática (se configurada)."""
    wa_id = msg.get("id", "")
    if wa_id and Message.objects.filter(wa_id=wa_id).exists():
        return  # dedup — a Meta pode reenviar
    if msg.get("type") != "text":
        return  # por ora só texto; mídia/outros tipos são ignorados

    from_num = msg.get("from", "")
    digitos = "".join(c for c in from_num if c.isdigit())
    if not digitos:
        return
    texto = (msg.get("text") or {}).get("body", "")
    if not texto.strip():
        return

    patient = _paciente_por_telefone(digitos)
    Message.objects.create(
        patient=patient,
        direction="entrada",
        canal="whatsapp",
        tipo="personalizada",
        status="recebido",
        corpo=texto,
        remetente=from_num,
        remetente_idx=idx_telefone(digitos),
        wa_id=wa_id,
    )

    reply = _cfg()["auto_reply"]
    if not reply:
        return
    resp = enviar_texto(digitos, reply)
    wa_resp_id = ((resp or {}).get("messages") or [{}])[0].get("id", "")
    Message.objects.create(
        patient=patient,
        direction="saida",
        canal="whatsapp",
        tipo="personalizada",
        status="enviado" if resp else "pendente",
        corpo=reply,
        remetente=from_num,
        enviado_em=timezone.now() if resp else None,
        wa_id=wa_resp_id,
    )


def testar_conexao() -> tuple[bool, str]:
    """GET no número registrado — valida token + phone_number_id."""
    c = _cfg()
    if not (c["phone_number_id"] and c["token"]):
        return False, "Preencha Phone Number ID e Access Token primeiro."
    try:
        r = httpx.get(
            f"{GRAPH_BASE}/{c['phone_number_id']}",
            params={"fields": "display_phone_number,verified_name,quality_rating"},
            headers=_headers(),
            timeout=20,
        )
        if r.status_code == 200:
            d = r.json()
            return True, (
                f"Conectado: {d.get('display_phone_number', '?')} "
                f"({d.get('verified_name', '?')}) — qualidade {d.get('quality_rating', '?')}"
            )
        return False, f"Meta respondeu {r.status_code}: {r.text[:200]}"
    except Exception as e:  # noqa: BLE001
        return False, f"Falha de rede: {e}"

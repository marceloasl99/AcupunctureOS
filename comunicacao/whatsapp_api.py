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


def _post_payload(digitos: str, payload: dict) -> dict | None:
    """POST genérico na Cloud API. Retorna a resposta da Meta ou None."""
    c = _cfg()
    if not (c["ativo"] and c["phone_number_id"] and c["token"]):
        return None
    try:
        r = httpx.post(
            f"{GRAPH_BASE}/{c['phone_number_id']}/messages",
            headers=_headers(),
            json={"messaging_product": "whatsapp", "to": _telefone_e164(digitos), **payload},
            timeout=20,
        )
        if r.status_code >= 400:
            logger.warning("WhatsApp API erro %s: %s", r.status_code, r.text[:300])
            return None
        return r.json()
    except Exception as e:  # noqa: BLE001
        logger.warning("WhatsApp API falhou: %s", e)
        return None


def enviar_texto(digitos: str, texto: str) -> dict | None:
    """Envia mensagem de texto via Cloud API."""
    return _post_payload(digitos, {"type": "text", "text": {"body": texto}})


def enviar_menu(digitos: str) -> dict | None:
    """Envia o menu interativo (list message — até 10 opções)."""
    opcoes = _menu_opcoes()
    rows = [
        {"id": str(o["id"]), "title": o["titulo"][:24], "description": o.get("desc", "")[:72]}
        for o in opcoes
    ]
    return _post_payload(digitos, {
        "type": "interactive",
        "interactive": {
            "type": "list",
            "body": {"text": "Olá! Como posso ajudar? Escolha uma opção:"},
            "action": {
                "button": "Ver opções",
                "sections": [{"title": "Menu", "rows": rows}],
            },
        },
    })


# Menu interativo do bot — opções fixas (máx. 10, limite da Cloud API).
# urgente=True → marca a mensagem para prioridade na tela do profissional.
MENU_BOT = [
    {"id": 1, "titulo": "Agendamento", "desc": "Marcar consulta",
     "urgente": True,
     "resposta": "Para agendar, me envie: nome completo, data e horário desejado. "
                 "O profissional confirma a disponibilidade em breve. ✅"},
    {"id": 2, "titulo": "Reagendar / desmarcar", "desc": "Alterar consulta",
     "urgente": True,
     "resposta": "Para reagendar ou desmarcar, me informe a data da consulta atual "
                 "e o novo horário desejado. O profissional confirma em breve. ✅"},
    {"id": 3, "titulo": "Preços", "desc": "Tabela de valores",
     "urgente": False, "resposta_key": "precos"},
    {"id": 4, "titulo": "Locais de atendimento", "desc": "Endereços e horários",
     "urgente": False, "resposta_key": "locais"},
    {"id": 5, "titulo": "Falar com o profissional", "desc": "Atendimento direto",
     "urgente": True,
     "resposta": "Certo! Já avisei o profissional — ele responde por aqui assim que puder. 🙏"},
    {"id": 6, "titulo": "Enviar documento/atestado", "desc": "Foto ou PDF",
     "urgente": False,
     "resposta": "Envie o documento em foto ou PDF por aqui mesmo. "
                 "O profissional analisa e responde em breve."},
    {"id": 7, "titulo": "Resultados de exame", "desc": "Foto ou PDF",
     "urgente": False,
     "resposta": "Envie foto ou PDF dos exames por aqui. "
                 "O profissional avalia na próxima consulta."},
    {"id": 8, "titulo": "Urgência", "desc": "Ajuda imediata",
     "urgente": True,
     "resposta": "Se for uma urgência, procure o pronto atendimento mais próximo "
                 "ou ligue 192 (SAMU). Para casos de acupuntura, "
                 "remova as agulhas e procure atendimento médico."},
    {"id": 9, "titulo": "Outros assuntos", "desc": "Dúvidas gerais",
     "urgente": False,
     "resposta": "Descreva sua mensagem que o profissional responde por aqui em breve."},
    {"id": 10, "titulo": "Reclamação / sugestão", "desc": "Feedback",
     "urgente": True,
     "resposta": "Obrigado pelo retorno! Registrei sua mensagem com prioridade "
                 "para o profissional avaliar."},
]

_SAUDACOES = ("oi", "olá", "ola", "bom dia", "boa tarde", "boa noite",
              "opa", "eae", "e ai", "hey", "hello", "menu", "ajuda", "inicio", "início")


def _menu_opcoes() -> list:
    precos = Setting.get("WHATSAPP_PRECOS", "").strip() or (
        "Consulte a tabela de preços diretamente com o profissional."
    )
    locais = Setting.get("WHATSAPP_LOCAIS", "").strip() or (
        "Endereço e horários disponíveis: consulte o profissional."
    )
    extra = {"precos": precos, "locais": locais}
    return [
        {**o, "resposta": extra.get(o.get("resposta_key"), o.get("resposta", ""))}
        for o in MENU_BOT
    ]


def _bot_ativo() -> bool:
    return Setting.get("WHATSAPP_BOT_MENU", "1") != "0"


def _selecao(msg: dict, texto: str) -> int | None:
    """Extrai a opção escolhida: list_reply/button_reply ou dígito solto."""
    inter = msg.get("interactive") or {}
    rid = (inter.get("list_reply") or {}).get("id") or (inter.get("button_reply") or {}).get("id")
    if rid and rid.isdigit():
        return int(rid)
    t = (texto or "").strip().lower()
    if t.isdigit() and 1 <= int(t) <= len(MENU_BOT):
        return int(t)
    if t.startswith(("opção", "opcao", "menu ")) and t[-1:].isdigit():
        return int(t[-1])
    return None


def _e_saudacao(texto: str) -> bool:
    t = (texto or "").strip().lower().rstrip("!.? ")
    return any(t == s or t.startswith(s + " ") for s in _SAUDACOES)


def _registrar_saida(digitos, from_num, patient, texto, urgente=False) -> Message:
    resp = enviar_texto(digitos, texto)
    wa_id = ((resp or {}).get("messages") or [{}])[0].get("id", "")
    return Message.objects.create(
        patient=patient, direction="saida", canal="whatsapp",
        tipo="personalizada", status="enviado" if resp else "pendente",
        corpo=texto, remetente=from_num, urgente=urgente,
        enviado_em=timezone.now() if resp else None, wa_id=wa_id,
    )


def _bot_atender(msg: dict, digitos: str, from_num: str, patient, texto: str, entrada: Message):
    """Menu interativo: saudação → lista; seleção → resposta da opção."""
    opcao = _selecao(msg, texto)
    if opcao is not None:
        item = next((o for o in _menu_opcoes() if o["id"] == opcao), None)
        if not item:
            return
        if item["urgente"] and not entrada.urgente:
            entrada.urgente = True
            entrada.save(update_fields=["urgente"])
        _registrar_saida(digitos, from_num, patient, item["resposta"], urgente=item["urgente"])
        return
    if _e_saudacao(texto):
        resp = enviar_menu(digitos)
        wa_id = ((resp or {}).get("messages") or [{}])[0].get("id", "")
        Message.objects.create(
            patient=patient, direction="saida", canal="whatsapp",
            tipo="personalizada", status="enviado" if resp else "pendente",
            corpo="[menu interativo]", remetente=from_num, wa_id=wa_id,
            enviado_em=timezone.now() if resp else None,
        )
        return
    reply = _cfg()["auto_reply"]
    if reply:
        _registrar_saida(digitos, from_num, patient, reply)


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
    mtype = msg.get("type")
    if mtype == "text":
        texto = (msg.get("text") or {}).get("body", "")
    elif mtype == "interactive":
        inter = msg.get("interactive") or {}
        lr = inter.get("list_reply") or inter.get("button_reply") or {}
        texto = lr.get("title") or lr.get("id") or ""
    else:
        return  # mídia/sticker/etc. ignorados por ora
    if not texto.strip():
        return

    from_num = msg.get("from", "")
    digitos = "".join(c for c in from_num if c.isdigit())
    if not digitos:
        return

    patient = _paciente_por_telefone(digitos)
    entrada = Message.objects.create(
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

    if _bot_ativo():
        _bot_atender(msg, digitos, from_num, patient, texto, entrada)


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

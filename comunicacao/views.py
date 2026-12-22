from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from agenda.models import Appointment
from pacientes.models import Patient

from . import msgs
from .models import Message


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ["patient", "appointment", "tipo", "corpo", "agendado_para"]
        widgets = {
            "corpo": forms.Textarea(attrs={"rows": 5}),
            "agendado_para": forms.DateTimeInput(attrs={"type": "datetime-local"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["patient"].queryset = Patient.objects.filter(ativo=True)
        for nome, field in self.fields.items():
            css = "form-select form-select-sm" if nome in (
                "patient", "appointment", "tipo"
            ) else "form-control form-control-sm"
            field.widget.attrs.setdefault("class", css)


@login_required
def message_list(request):
    status = request.GET.get("status", "")
    direcao = request.GET.get("direcao", "")
    urgente = request.GET.get("urgente", "") == "1"
    data_de = request.GET.get("data_de", "")
    data_ate = request.GET.get("data_ate", "")
    q = request.GET.get("q", "").strip()

    # ação em massa: marcar todas as recebidas como respondidas
    if request.method == "POST" and request.POST.get("acao") == "todas_respondidas":
        n = Message.objects.filter(
            direction="entrada", status="recebido"
        ).update(status="respondido")
        messages.success(request, f"{n} mensagem(ns) marcada(s) como respondida(s).")
        return redirect(request.path)

    qs = Message.objects.select_related("patient").all()
    if status in dict(Message.STATUS_CHOICES):
        qs = qs.filter(status=status)
    if direcao in ("entrada", "saida"):
        qs = qs.filter(direction=direcao)
    if urgente:
        qs = qs.filter(urgente=True)
    if q:
        from core.crypto import idx_telefone
        from django.db.models import Q

        digitos = "".join(c for c in q if c.isdigit())
        qs = qs.filter(
            Q(patient__nome__icontains=q)
            | Q(remetente_idx=idx_telefone(digitos))
        )
    # entrada pendente de resposta primeiro, depois urgentes, mais recentes
    qs = qs.order_by("-urgente", "-criado_em")
    if data_de:
        qs = qs.filter(criado_em__date__gte=data_de)
    if data_ate:
        qs = qs.filter(criado_em__date__lte=data_ate)
    return render(
        request,
        "comunicacao/list.html",
        {
            "mensagens": qs[:200],
            "status": status,
            "direcao": direcao,
            "urgente": urgente,
            "data_de": data_de,
            "data_ate": data_ate,
            "q": q,
            "n_recebidas": Message.objects.filter(
                direction="entrada", status="recebido"
            ).count(),
            "status_choices": Message.STATUS_CHOICES,
            "form": MessageForm(),
        },
    )


@login_required
def message_respondida(request, pk):
    """Marca uma mensagem recebida como respondida (sai da fila de atenção)."""
    msg = get_object_or_404(Message, pk=pk, direction="entrada")
    if request.method == "POST":
        msg.status = "respondido"
        msg.save(update_fields=["status"])
        messages.success(request, "Mensagem marcada como respondida.")
    return redirect("message_list")


@login_required
def message_create(request):
    initial = {}
    if request.method == "GET":
        # ?tipo=lembrete&patient=1&appointment=2 → pré-preenche com o template configurado
        tipo = request.GET.get("tipo", "")
        chave = msgs.template_para_tipo(tipo)
        patient = Patient.objects.filter(pk=request.GET.get("patient")).first()
        appointment = Appointment.objects.filter(pk=request.GET.get("appointment")).first()
        if patient:
            initial["patient"] = patient
        if appointment:
            initial["appointment"] = appointment
        if tipo:
            initial["tipo"] = tipo
        if chave and (patient or appointment):
            initial["corpo"] = msgs.render(chave, patient=patient, appointment=appointment)
    form = MessageForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        msg = form.save()
        messages.success(request, "Mensagem adicionada à fila.")
        return redirect("message_list")
    return render(request, "comunicacao/form.html", {"form": form, "title": "Nova mensagem"})


@login_required
def message_mark_sent(request, pk):
    msg = get_object_or_404(Message, pk=pk)
    if request.method == "POST":
        msg.status = "enviado"
        msg.enviado_em = timezone.now()
        msg.save(update_fields=["status", "enviado_em"])
        messages.success(request, "Mensagem marcada como enviada.")
    return redirect("message_list")


def webhook_whatsapp(request):
    """Endpoint público p/ a WhatsApp Cloud API (Meta).

    GET  → handshake de verificação (verify_token)
    POST → recebe mensagens; verifica assinatura HMAC e registra.
    Sem login — a autenticação é a assinatura do app_secret.
    """
    from . import whatsapp_api

    if request.method == "GET":
        return whatsapp_api.webhook_verify(request)
    if request.method == "POST":
        return whatsapp_api.webhook_receive(request)
    return HttpResponseNotAllowed(["GET", "POST"])

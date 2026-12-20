from django.db import models
from django.utils import timezone

from core.crypto import EncryptedCharField, EncryptedTextField
from pacientes.models import Patient


class Message(models.Model):
    CANAL_CHOICES = [
        ("whatsapp", "WhatsApp"),
        ("email", "E-mail"),
    ]
    TIPO_CHOICES = [
        ("confirmacao", "Confirmação de agendamento"),
        ("lembrete", "Lembrete"),
        ("reagendamento", "Reagendamento"),
        ("anamnese", "Link de anamnese"),
        ("pagamento", "Link de pagamento"),
        ("retorno", "Convite de retorno"),
        ("personalizada", "Personalizada"),
    ]
    STATUS_CHOICES = [
        ("pendente", "Pendente de envio"),
        ("enviado", "Enviado"),
        ("recebido", "Recebida"),
        ("respondido", "Respondida"),
        ("cancelado", "Cancelado"),
    ]
    DIRECAO_CHOICES = [
        ("saida", "Saída"),
        ("entrada", "Entrada"),
    ]

    patient = models.ForeignKey(
        Patient, on_delete=models.CASCADE, related_name="messages",
        null=True, blank=True,
    )
    appointment = models.ForeignKey(
        "agenda.Appointment", on_delete=models.SET_NULL, null=True, blank=True, related_name="messages"
    )
    direction = models.CharField("direção", max_length=10, choices=DIRECAO_CHOICES, default="saida")
    canal = models.CharField("canal", max_length=20, choices=CANAL_CHOICES, default="whatsapp")
    tipo = models.CharField("tipo", max_length=20, choices=TIPO_CHOICES, default="personalizada")
    corpo = EncryptedTextField("mensagem")
    status = models.CharField("status", max_length=20, choices=STATUS_CHOICES, default="pendente")
    remetente = EncryptedCharField("remetente", max_length=30, blank=True)
    remetente_idx = models.CharField("índice cego do remetente", max_length=64, blank=True)
    wa_id = models.CharField("id WhatsApp (Meta)", max_length=120, blank=True)
    urgente = models.BooleanField("requer atenção prioritária", default=False)
    agendado_para = models.DateTimeField("enviar em", null=True, blank=True)
    criado_em = models.DateTimeField("criado em", default=timezone.now)
    enviado_em = models.DateTimeField("enviado em", null=True, blank=True)

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "mensagem"
        verbose_name_plural = "mensagens"

    def __str__(self):
        alvo = self.patient or self.remetente or "—"
        direcao = "←" if self.direction == "entrada" else "→"
        return f"{direcao} {self.get_tipo_display()} {alvo}"

    @property
    def wa_link(self):
        if not self.patient:
            return ""
        from . import msgs

        return msgs.wa_link(self.patient, self.corpo)

    @property
    def wa_link_remetente(self):
        """wa.me para conversar com o remetente/paciente — sem texto pré-preenchido."""
        if self.patient:
            digitos = "".join(c for c in (self.patient.telefone or "") if c.isdigit())
        else:
            digitos = "".join(c for c in (self.remetente or "") if c.isdigit())
        if not digitos:
            return ""
        if digitos.startswith("0"):
            digitos = digitos[1:]
        if not digitos.startswith("55") and len(digitos) <= 11:
            digitos = "55" + digitos
        return f"https://wa.me/{digitos}"

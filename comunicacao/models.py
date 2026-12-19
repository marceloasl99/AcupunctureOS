from django.db import models
from django.utils import timezone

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
        ("cancelado", "Cancelado"),
    ]

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="messages")
    appointment = models.ForeignKey(
        "agenda.Appointment", on_delete=models.SET_NULL, null=True, blank=True, related_name="messages"
    )
    canal = models.CharField("canal", max_length=20, choices=CANAL_CHOICES, default="whatsapp")
    tipo = models.CharField("tipo", max_length=20, choices=TIPO_CHOICES, default="personalizada")
    corpo = models.TextField("mensagem")
    status = models.CharField("status", max_length=20, choices=STATUS_CHOICES, default="pendente")
    agendado_para = models.DateTimeField("enviar em", null=True, blank=True)
    criado_em = models.DateTimeField("criado em", default=timezone.now)
    enviado_em = models.DateTimeField("enviado em", null=True, blank=True)

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "mensagem"
        verbose_name_plural = "mensagens"

    def __str__(self):
        return f"{self.get_tipo_display()} → {self.patient}"

    @property
    def wa_link(self):
        numero = "".join(c for c in self.patient.telefone if c.isdigit())
        if numero.startswith("0"):
            numero = numero[1:]
        if not numero.startswith("55"):
            numero = f"55{numero}"
        from urllib.parse import quote

        return f"https://wa.me/{numero}?text={quote(self.corpo)}"

from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateTimeRangeField, RangeOperators
from django.db import models
from django.utils import timezone

from core.crypto import EncryptedCharField, EncryptedTextField
from pacientes.models import Patient


class SessionPackage(models.Model):
    """Pacote de sessões contratado pelo paciente (ex.: 5 ou 10 sessões)."""

    STATUS_CHOICES = [
        ("ativo", "Ativo"),
        ("esgotado", "Esgotado"),
        ("cancelado", "Cancelado"),
        ("vencido", "Vencido"),
    ]

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="pacotes")
    total_sessoes = models.PositiveIntegerField("total de sessões")
    sessoes_usadas = models.PositiveIntegerField("sessões usadas", default=0)
    valor_total = models.DecimalField(
        "valor total (R$)", max_digits=10, decimal_places=2, null=True, blank=True
    )
    comprado_em = models.DateField("comprado em", default=timezone.localdate)
    validade = models.DateField("válido até", null=True, blank=True)
    status = models.CharField("status", max_length=20, choices=STATUS_CHOICES, default="ativo")
    observacoes = EncryptedTextField("observações", blank=True)
    criado_em = models.DateTimeField("criado em", default=timezone.now)

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "pacote de sessões"
        verbose_name_plural = "pacotes de sessões"

    def __str__(self):
        return f"Pacote {self.total_sessoes}x — {self.patient} ({self.sessoes_restantes} restantes)"

    @property
    def sessoes_restantes(self):
        return max(0, self.total_sessoes - self.sessoes_usadas)

    @property
    def valor_por_sessao(self):
        if self.valor_total and self.total_sessoes:
            return self.valor_total / self.total_sessoes
        return None


def atualizar_pacotes_vencidos() -> int:
    """Marca automaticamente como 'vencido' pacotes ativos com validade expirada."""
    hoje = timezone.localdate()
    return SessionPackage.objects.filter(
        status="ativo", validade__isnull=False, validade__lt=hoje
    ).update(status="vencido")


class Appointment(models.Model):
    STATUS_CHOICES = [
        ("agendado", "Agendado"),
        ("confirmado", "Confirmado"),
        ("em_atendimento", "Em atendimento"),
        ("concluido", "Concluído"),
        ("faltou", "Não compareceu"),
        ("cancelado", "Cancelado"),
        ("remarcado", "Remarcado"),
    ]
    STATUS_ATIVOS = ["agendado", "confirmado", "em_atendimento"]

    patient = models.ForeignKey(
        Patient, on_delete=models.PROTECT, related_name="appointments", null=True, blank=True
    )
    nome_paciente_livre = EncryptedCharField("nome (sem cadastro)", blank=True)
    LOCAL_CHOICES = [
        ("consultorio", "Consultório"),
        ("domicilio", "Domicílio"),
        ("online", "Online"),
    ]
    local = models.CharField("local", max_length=20, choices=LOCAL_CHOICES, default="consultorio")
    inicio = models.DateTimeField("início")
    fim = models.DateTimeField("fim")
    periodo = DateTimeRangeField("período", null=True, blank=True)
    status = models.CharField("status", max_length=20, choices=STATUS_CHOICES, default="agendado")
    origem = models.CharField("origem", max_length=50, default="manual")
    is_bloqueio = models.BooleanField("bloqueio de agenda", default=False)
    serie_id = models.CharField(
        "id da série recorrente", max_length=36, blank=True, db_index=True
    )
    valor = models.DecimalField(
        "valor (R$)", max_digits=10, decimal_places=2, null=True, blank=True
    )
    pacote = models.ForeignKey(
        SessionPackage,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="agendamentos",
    )
    observacoes = EncryptedTextField("observações", blank=True)
    criado_em = models.DateTimeField("criado em", default=timezone.now)
    atualizado_em = models.DateTimeField("atualizado em", auto_now=True)

    class Meta:
        ordering = ["inicio"]
        verbose_name = "agendamento"
        verbose_name_plural = "agendamentos"
        constraints = [
            ExclusionConstraint(
                name="appointment_no_overlap",
                expressions=[
                    ("periodo", RangeOperators.OVERLAPS),
                ],
                condition=models.Q(
                    status__in=["agendado", "confirmado", "em_atendimento"],
                    periodo__isnull=False,
                ),
            ),
        ]

    def __str__(self):
        nome = self.patient.nome if self.patient else self.nome_paciente_livre or "—"
        return f"{nome} — {self.inicio:%d/%m %H:%M}"

    @property
    def duracao_min(self):
        return int((self.fim - self.inicio).total_seconds() // 60)

    @property
    def paciente_nome(self):
        return self.patient.nome if self.patient else self.nome_paciente_livre or "—"

    def save(self, *args, **kwargs):
        if self.inicio and self.fim:
            self.periodo = (self.inicio, self.fim)
        super().save(*args, **kwargs)

    def clean_overlap(self):
        """Validação amigável antes do constraint do banco."""
        conflitos = Appointment.objects.filter(
            periodo__overlap=(self.inicio, self.fim),
            status__in=self.STATUS_ATIVOS,
        ).exclude(pk=self.pk)
        if conflitos.exists():
            return conflitos.first()
        return None


class ListaEspera(models.Model):
    """Fila de pacientes aguardando horário/encaixe na agenda."""

    TURNO_CHOICES = [
        ("qualquer", "Qualquer horário"),
        ("manha", "Manhã"),
        ("tarde", "Tarde"),
        ("noite", "Noite"),
    ]
    STATUS_CHOICES = [
        ("aguardando", "Aguardando"),
        ("agendado", "Encaixado / agendado"),
        ("cancelado", "Cancelado"),
    ]

    patient = models.ForeignKey(
        Patient, on_delete=models.CASCADE, related_name="lista_espera"
    )
    turno = models.CharField(
        "turno preferencial", max_length=15, choices=TURNO_CHOICES, default="qualquer"
    )
    dias_preferidos = models.CharField(
        "dias preferidos", max_length=100, blank=True,
        help_text="Ex.: Seg, Qua, Sex",
    )
    observacoes = EncryptedTextField("observações", blank=True)
    status = models.CharField(
        "status", max_length=15, choices=STATUS_CHOICES, default="aguardando"
    )
    criado_em = models.DateTimeField("criado em", default=timezone.now)

    class Meta:
        ordering = ["criado_em"]
        verbose_name = "item da lista de espera"
        verbose_name_plural = "lista de espera"

    def __str__(self):
        return f"Espera: {self.patient} ({self.get_turno_display()})"

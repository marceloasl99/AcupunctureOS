from django.db import models
from django.utils import timezone

from core.crypto import EncryptedCharField, EncryptedJSONField, EncryptedTextField
from financeiro.models import Transaction
from pacientes.models import Patient


class DocumentoFiscal(models.Model):
    """Recibo ou NFS-e emitido para um paciente/transação."""

    TIPO_CHOICES = [
        ("recibo", "Recibo"),
        ("nfse", "NFS-e"),
    ]
    STATUS_CHOICES = [
        ("rascunho", "Rascunho"),
        ("emitido", "Emitido"),
        ("cancelamento_solicitado", "Cancelamento solicitado"),
        ("cancelado", "Cancelado"),
        ("erro", "Erro"),
    ]

    patient = models.ForeignKey(
        Patient, on_delete=models.CASCADE, related_name="documentos_fiscais"
    )
    transaction = models.ForeignKey(
        Transaction,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="documentos_fiscais",
    )
    tipo = models.CharField("tipo", max_length=10, choices=TIPO_CHOICES)
    numero = models.CharField("número", max_length=20)
    serie = models.CharField("série", max_length=10, blank=True)
    discriminacao = EncryptedCharField("discriminação", blank=True)
    valor_servico = models.DecimalField(
        "valor do serviço (R$)", max_digits=10, decimal_places=2
    )
    aliquota_iss = models.DecimalField(
        "alíquota ISS (%)", max_digits=5, decimal_places=2, default=0
    )
    valor_iss = models.DecimalField(
        "ISS (R$)", max_digits=10, decimal_places=2, default=0
    )
    status = models.CharField(
        "status", max_length=25, choices=STATUS_CHOICES, default="rascunho"
    )
    # dados da nota oficial (preenchidos ao emitir no portal/API)
    numero_oficial = models.CharField("nº NFS-e oficial", max_length=30, blank=True)
    chave_acesso = models.CharField("chave de acesso", max_length=60, blank=True)
    codigo_verificacao = models.CharField("código verificação", max_length=30, blank=True)
    data_emissao_nfse = models.DateField("data emissão NFS-e", null=True, blank=True)
    motivo_cancelamento = models.CharField("motivo cancelamento", max_length=300, blank=True)
    pdf = models.FileField("PDF", upload_to="fiscal/%Y/%m/", null=True, blank=True)
    payload = EncryptedJSONField("dados fiscais (NFS-e)", default=dict, blank=True)
    email_destino = EncryptedCharField("e-mail de envio", blank=True)
    email_enviado_em = models.DateTimeField("e-mail enviado em", null=True, blank=True)
    emitido_em = models.DateTimeField("emitido em", null=True, blank=True)
    cancelado_em = models.DateTimeField("cancelado em", null=True, blank=True)
    observacoes = EncryptedTextField("observações", blank=True)
    criado_em = models.DateTimeField("criado em", default=timezone.now)

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "documento fiscal"
        verbose_name_plural = "documentos fiscais"

    def __str__(self):
        return f"{self.get_tipo_display()} {self.numero} — {self.patient}"

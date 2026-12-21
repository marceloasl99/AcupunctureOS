from django.db import models
from django.utils import timezone

from core.crypto import EncryptedCharField, EncryptedTextField
from agenda.models import Appointment, SessionPackage
from pacientes.models import Patient


class Transaction(models.Model):
    TIPO_CHOICES = [
        ("entrada", "Entrada"),
        ("saida", "Saída"),
    ]
    CATEGORIA_ENTRADA = [
        ("sessao", "Sessão avulsa"),
        ("pacote", "Pacote de sessões"),
        ("consulta", "Consulta/avaliação"),
        ("convenio", "Convênio/plano de saúde"),
        ("outro", "Outro"),
    ]
    CATEGORIA_SAIDA = [
        ("material", "Material de consumo"),
        ("transporte", "Transporte/corrida"),
        ("aluguel", "Aluguel/ponto"),
        ("software", "Software/ferramentas"),
        ("imposto", "Impostos"),
        ("taxas", "Taxas bancárias/gateway"),
        ("pessoal", "Pessoal/terceiros"),
        ("outro", "Outro"),
    ]
    METODO_CHOICES = [
        ("dinheiro", "Dinheiro"),
        ("pix", "Pix"),
        ("cartao_credito", "Cartão de crédito"),
        ("cartao_debito", "Cartão de débito"),
        ("transferencia", "Transferência"),
        ("outro", "Outro"),
    ]
    STATUS_CHOICES = [
        ("previsto", "Previsto (a receber/pagar)"),
        ("efetivado", "Efetivado"),
        ("cancelado", "Cancelado"),
    ]

    tipo = models.CharField("tipo", max_length=10, choices=TIPO_CHOICES)
    categoria = models.CharField("categoria", max_length=30)
    descricao = EncryptedCharField("descrição", blank=True)
    valor = models.DecimalField("valor (R$)", max_digits=10, decimal_places=2)
    taxa = models.DecimalField(
        "taxa/custo do meio (R$)", max_digits=10, decimal_places=2, default=0
    )
    imposto = models.DecimalField(
        "imposto provisionado (R$)", max_digits=10, decimal_places=2, default=0
    )
    data = models.DateField("data", default=timezone.localdate)
    metodo = models.CharField(
        "método", max_length=20, choices=METODO_CHOICES, default="pix"
    )
    status = models.CharField(
        "status", max_length=10, choices=STATUS_CHOICES, default="efetivado"
    )
    patient = models.ForeignKey(
        Patient, on_delete=models.SET_NULL, null=True, blank=True, related_name="transacoes"
    )
    appointment = models.ForeignKey(
        Appointment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transacoes",
    )
    pacote = models.ForeignKey(
        SessionPackage,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transacoes",
    )
    observacoes = EncryptedTextField("observações", blank=True)
    criado_em = models.DateTimeField("criado em", default=timezone.now)

    class Meta:
        ordering = ["-data", "-criado_em"]
        verbose_name = "transação"
        verbose_name_plural = "transações"

    def __str__(self):
        return f"{self.get_tipo_display()} R$ {self.valor} — {self.descricao}"

    @property
    def valor_liquido(self):
        """Valor descontando taxa operacional (entradas) ou somando custo (saídas)."""
        sinal = 1 if self.tipo == "entrada" else -1
        return sinal * (self.valor - (self.taxa or 0))

    def get_categoria_display_custom(self):
        choices = (
            self.CATEGORIA_ENTRADA if self.tipo == "entrada" else self.CATEGORIA_SAIDA
        )
        return dict(choices).get(self.categoria, self.categoria)


class Plano(models.Model):
    """Modelo comercial de pacote de sessões (ex.: 'Pacote 4 sessões').

    Usado para pré-preencher a criação de pacotes na ficha do paciente.
    tipo=convenio marca planos de saúde/convênios (reembolso) — o
    profissional ainda precisa estar credenciado no convênio para atender.
    """

    TIPO_CHOICES = [
        ("particular", "Particular"),
        ("convenio", "Convênio / plano de saúde"),
    ]

    nome = models.CharField("nome do plano", max_length=100)
    tipo = models.CharField("tipo", max_length=15, choices=TIPO_CHOICES, default="particular")
    total_sessoes = models.PositiveIntegerField("nº de sessões")
    valor = models.DecimalField(
        "valor (R$)", max_digits=10, decimal_places=2, null=True, blank=True
    )
    observacao = models.CharField("observação", max_length=200, blank=True)
    ordem = models.PositiveIntegerField("ordem", default=0)
    ativo = models.BooleanField("ativo", default=True)
    criado_em = models.DateTimeField("criado em", default=timezone.now)

    class Meta:
        ordering = ["ordem", "total_sessoes", "nome"]
        verbose_name = "plano de sessões"
        verbose_name_plural = "planos de sessões"

    def __str__(self):
        return f"{self.nome} ({self.total_sessoes}x)"

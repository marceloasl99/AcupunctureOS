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

    # Plano de contas contábil (espelha o do escritório de contabilidade)
    PLANO_CONTAS = [
        # receitas
        ("receita_servicos", "Receita de serviços"),
        ("receita_convenios", "Receita de convênios"),
        ("receita_outros", "Outras receitas"),
        ("rendimento_aplic", "Rendimento de aplicações"),
        # despesas — lista do escritório contábil
        ("agua_esgoto", "Água / Esgoto"),
        ("alimentacao", "Alimentação"),
        ("alugueis", "Aluguéis e arrendamento"),
        ("distribuicao_lucro", "Antecipação de distribuição de lucro"),
        ("assistencia_medica", "Assistência médica/social"),
        ("associacao_classe", "Associação de classe"),
        ("ativo_imobilizado", "Ativo Imobilizado"),
        ("cofins", "COFINS"),
        ("combustivel", "Combustível"),
        ("compra_mercadoria", "Compra de Mercadoria - Fornecedores"),
        ("computadores", "Computadores e periféricos"),
        ("condominio", "Condomínio"),
        ("contribuicao", "Contribuição/donativos"),
        ("correios", "Correios"),
        ("csll", "CSLL"),
        ("csrf", "CSRF - Contribuições Sociais Retido na Fonte"),
        ("cursos", "Cursos e Treinamentos"),
        ("das", "DAS - Documento de Arrecadação do Simples Nacional"),
        ("despesas_bancarias", "Despesas Bancárias"),
        ("manutencao_loja", "Despesas com manutenção"),
        ("despesas_veiculos", "Despesas com veículos"),
        ("direitos_autorais", "Direitos autorais"),
        ("encargos_juros", "Encargos e Juros de Mora"),
        ("farmacia", "Farmácia"),
        ("ferias", "Férias"),
        ("fgts", "FGTS"),
        ("gas", "Gás"),
        ("honorarios_contab", "Honorários de contabilidade"),
        ("icms_difal", "ICMS - Difal"),
        ("impressos", "Impressos"),
        ("indenizacoes", "Indenizações/aviso prévio"),
        ("inss_irrf", "INSS e IRRF"),
        ("irpj", "IRPJ"),
        ("irrf", "IRRF - Imposto de Renda Retido na Fonte"),
        ("issqn", "ISSQN - Imposto Sobre Serviço de Qualquer Natureza"),
        ("legais_judiciais", "Legais e judiciais"),
        ("luz_energia", "Luz e energia"),
        ("maquinas", "Máquinas equipamentos e ferramentas"),
        ("materiais_consumo", "Materiais de Consumo"),
        ("moveis_utensilios", "Móveis e utensílios"),
        ("movimentacao_contas", "Movimentação entre contas e aplicações"),
        ("multas_transito", "Multas de trânsito"),
        ("multas_fiscais", "Multas fiscais"),
        ("emprestimos", "Pagamento de Empréstimos"),
        ("pis", "PIS"),
        ("pro_labore", "Pró-Labore"),
        ("propaganda", "Propaganda e publicidade"),
        ("salarios", "Salários e ordenados"),
        ("seguros", "Seguros"),
        ("servicos_pf", "Serviços terceiros pessoa física"),
        ("servicos_pj", "Serviços terceiros pessoa jurídica"),
        ("taxas_contribuicoes", "Taxas e Contribuições"),
        ("telefone", "Telefone"),
        ("vale_transporte", "Vale transporte"),
        ("veiculos", "Veículos"),
        ("viagens", "Viagens e representações"),
        # acréscimos úteis ao consultório
        ("transporte_desloc", "Transporte e deslocamento"),
        ("software_assinaturas", "Software e assinaturas"),
        ("internet", "Internet e sistemas"),
        ("despesas_diversas", "Despesas diversas"),
    ]

    # mapa categoria financeira → conta contábil (default quando conta vazia)
    CONTA_POR_CATEGORIA = {
        "entrada": {
            "sessao": "receita_servicos",
            "pacote": "receita_servicos",
            "consulta": "receita_servicos",
            "convenio": "receita_convenios",
            "outro": "receita_outros",
        },
        "saida": {
            "material": "materiais_consumo",
            "transporte": "transporte_desloc",
            "aluguel": "alugueis",
            "software": "software_assinaturas",
            "imposto": "issqn",
            "taxas": "despesas_bancarias",
            "pessoal": "salarios",
            "outro": "despesas_diversas",
        },
    }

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
    conta = models.CharField(
        "conta contábil", max_length=40, blank=True,
        help_text="Conta do plano de contas (livro caixa/balancete)",
    )
    observacoes = EncryptedTextField("observações", blank=True)
    criado_em = models.DateTimeField("criado em", default=timezone.now)

    class Meta:
        ordering = ["-data", "-criado_em"]
        verbose_name = "transação"
        verbose_name_plural = "transações"

    def save(self, *args, **kwargs):
        if not self.conta:
            self.conta = self.CONTA_POR_CATEGORIA.get(self.tipo, {}).get(
                self.categoria, ""
            )
        super().save(*args, **kwargs)

    def get_conta_display_custom(self):
        return dict(self.PLANO_CONTAS).get(self.conta, self.conta or "—")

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

from decimal import Decimal

from django.db import models
from django.utils import timezone


class Material(models.Model):
    """Material de consumo do consultório (agulhas, moxa, copos etc.)."""

    UNIDADES = [
        ("un", "unidades"),
        ("pct", "pacotes"),
        ("cx", "caixas"),
        ("kg", "kg"),
        ("g", "gramas"),
        ("l", "litros"),
        ("ml", "ml"),
    ]

    CATEGORIAS = [
        ("agulhas", "Agulhas"),
        ("moxa", "Moxa / termoterapia"),
        ("assepsia", "Assepsia / antissépticos"),
        ("protecao", "Proteção (luvas, papel)"),
        ("acessorios", "Acessórios (ventosas etc.)"),
        ("outros", "Outros"),
    ]

    nome = models.CharField("material", max_length=150)
    categoria = models.CharField(
        "categoria", max_length=15, choices=CATEGORIAS, default="outros"
    )
    unidade = models.CharField("unidade", max_length=5, choices=UNIDADES, default="un")
    estoque_atual = models.DecimalField(
        "estoque atual", max_digits=10, decimal_places=2, default=0
    )
    consumo_semanal = models.DecimalField(
        "consumo médio/semana",
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Ex.: 10 sessões/sem × 2 agulhas = 20",
    )
    uso_por_sessao = models.DecimalField(
        "usos por sessão",
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Quantos usos o material tem numa sessão típica — base do custo por paciente",
    )
    qtd_por_uso = models.DecimalField(
        "qtd. de estoque por uso",
        max_digits=10,
        decimal_places=2,
        default=1,
        help_text="Quanto do estoque 1 uso consome — ex.: 3 g de algodão, 20 ml de álcool, 1 agulha",
    )
    estoque_minimo = models.DecimalField(
        "estoque mínimo", max_digits=10, decimal_places=2, null=True, blank=True
    )
    fornecedor = models.CharField("fornecedor", max_length=150, blank=True)
    prazo_entrega_dias = models.PositiveIntegerField(
        "prazo de entrega (dias)", default=7
    )
    custo_unitario = models.DecimalField(
        "custo unitário (R$)", max_digits=10, decimal_places=2, null=True, blank=True
    )
    observacoes = models.TextField("observações", blank=True)
    mostrar_atendimento = models.BooleanField(
        "mostrar no atendimento", default=True,
        help_text="Aparece como opção de insumo na tela de atendimento",
    )
    ativo = models.BooleanField("ativo", default=True)
    criado_em = models.DateTimeField("criado em", default=timezone.now)

    class Meta:
        ordering = ["nome"]
        verbose_name = "material"
        verbose_name_plural = "materiais"

    def __str__(self):
        return f"{self.nome} ({self.estoque_atual} {self.get_unidade_display()})"

    @property
    def unidade_contavel(self):
        """Unidades de contagem (não dá para usar 'meia agulha'); g/kg/l/ml/m admitem fração."""
        return self.unidade in ("un", "cx", "pct")

    @property
    def custo_sessao(self):
        """Custo estimado deste material por sessão (None se faltar dado)."""
        if self.custo_unitario is None or not self.uso_por_sessao:
            return None
        return self.custo_unitario * self.qtd_por_uso * self.uso_por_sessao

    @property
    def consumo_dia(self):
        if not self.consumo_semanal:
            return Decimal("0")
        return self.consumo_semanal / Decimal("7")

    @property
    def dias_ate_zerar(self):
        """Dias até o estoque acabar na média de consumo (None = sem consumo)."""
        cd = self.consumo_dia
        if cd <= 0:
            return None
        return int(self.estoque_atual / cd) if self.estoque_atual > 0 else 0

    @property
    def data_zerar(self):
        d = self.dias_ate_zerar
        return timezone.localdate() + timezone.timedelta(days=d) if d is not None else None

    @property
    def data_reposicao(self):
        """Último dia para pedir, considerando o prazo de entrega."""
        d = self.dias_ate_zerar
        if d is None:
            return None
        return timezone.localdate() + timezone.timedelta(
            days=d - self.prazo_entrega_dias
        )

    @property
    def status(self):
        """ok | atencao | comprar_ja | zerado | sem_consumo"""
        if self.estoque_atual <= 0:
            return "zerado"
        d = self.dias_ate_zerar
        if d is None:
            return "sem_consumo"
        if d <= self.prazo_entrega_dias:
            return "comprar_ja"
        if (
            d <= self.prazo_entrega_dias * 2
            or (self.estoque_minimo and self.estoque_atual <= self.estoque_minimo)
        ):
            return "atencao"
        return "ok"


class Movimentacao(models.Model):
    """Entrada/saída/ajuste de estoque de um material."""

    TIPO_CHOICES = [
        ("entrada", "Entrada (compra/reposição)"),
        ("saida", "Saída (uso/baixa)"),
        ("ajuste", "Ajuste de inventário"),
    ]

    material = models.ForeignKey(
        Material, on_delete=models.CASCADE, related_name="movimentacoes"
    )
    tipo = models.CharField("tipo", max_length=10, choices=TIPO_CHOICES)
    quantidade = models.DecimalField("quantidade", max_digits=10, decimal_places=2)
    motivo = models.CharField("motivo", max_length=200, blank=True)
    data = models.DateField("data", default=timezone.localdate)
    criado_em = models.DateTimeField("criado em", default=timezone.now)

    class Meta:
        ordering = ["-data", "-criado_em"]
        verbose_name = "movimentação de estoque"
        verbose_name_plural = "movimentações de estoque"

    def __str__(self):
        return f"{self.get_tipo_display()} {self.quantidade} — {self.material.nome}"

    def save(self, *args, **kwargs):
        if not self.pk:
            q = self.quantidade
            if self.tipo == "entrada":
                self.material.estoque_atual += q
            elif self.tipo == "saida":
                self.material.estoque_atual = max(Decimal("0"), self.material.estoque_atual - q)
            elif self.tipo == "ajuste":
                self.material.estoque_atual = q
            self.material.save(update_fields=["estoque_atual"])
        super().save(*args, **kwargs)


class CustoFixo(models.Model):
    """Custo fixo do consultório rateado por sessão ou cobrado por domicílio."""

    CATEGORIAS = [
        ("aluguel", "Aluguel"),
        ("condominio", "Condomínio"),
        ("energia", "Energia elétrica"),
        ("agua", "Água"),
        ("internet", "Internet"),
        ("transporte", "Transporte"),
        ("software", "Software/ferramentas"),
        ("infra_sistema", "VPS / sistema (infra)"),
        ("suporte", "Suporte / manutenção"),
        ("pessoal", "Pessoal / terceirizados"),
        ("outros", "Outros"),
    ]

    TIPO_CHOICES = [
        ("mensal", "Fixo mensal (rateado por sessão)"),
        ("domicilio", "Por atendimento a domicílio"),
        ("pontual", "Pontual (não entra no rateio mensal)"),
    ]

    nome = models.CharField("custo", max_length=150)
    categoria = models.CharField(
        "categoria", max_length=20, choices=CATEGORIAS, default="outros"
    )
    tipo = models.CharField("tipo", max_length=10, choices=TIPO_CHOICES, default="mensal")
    valor = models.DecimalField("valor (R$)", max_digits=10, decimal_places=2)
    observacao = models.CharField("observação", max_length=200, blank=True)
    ativo = models.BooleanField("ativo", default=True)
    criado_em = models.DateTimeField("criado em", default=timezone.now)

    class Meta:
        ordering = ["tipo", "nome"]
        verbose_name = "custo fixo"
        verbose_name_plural = "custos fixos"

    def __str__(self):
        return f"{self.nome} — R$ {self.valor}"

    @property
    def valor_mensal(self):
        """Quanto este custo representa por mês (só itens 'mensal' entram)."""
        return self.valor if self.tipo == "mensal" else Decimal("0")

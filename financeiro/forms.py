import decimal
import json

from django import forms

from agenda.models import Appointment, SessionPackage
from pacientes.models import Patient

from .models import Transaction


# Descrições prontas por categoria — preenchidas automaticamente no campo
# descrição quando o usuário escolhe a categoria (editável depois).
SUGESTOES_DESCRICAO = {
    "sessao": "Sessão de acupuntura",
    "pacote": "Pacote de sessões",
    "consulta": "Consulta/avaliação inicial",
    "outro": "",
    "material": "Compra de material de consumo",
    "transporte": "Transporte/corrida (ex.: Uber p/ domicílio)",
    "aluguel": "Aluguel/ponto do consultório",
    "software": "Software/ferramentas",
    "imposto": "Impostos do mês",
    "taxas": "Taxas bancárias/gateway",
    "pessoal": "Pagamento a terceiros",
}


class TransactionForm(forms.ModelForm):
    categoria = forms.ChoiceField(label="categoria", required=True)

    class Meta:
        model = Transaction
        fields = [
            "tipo",
            "categoria",
            "descricao",
            "valor",
            "taxa",
            "imposto",
            "data",
            "metodo",
            "status",
            "patient",
            "appointment",
            "pacote",
            "conta",
            "observacoes",
        ]
        widgets = {
            "data": forms.DateInput(attrs={"type": "date"}),
            "observacoes": forms.Textarea(attrs={"rows": 2}),
            "valor": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
            "taxa": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
            "imposto": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["patient"].queryset = Patient.objects.filter(ativo=True)
        self.fields["patient"].required = False
        self.fields["appointment"].queryset = Appointment.objects.select_related(
            "patient"
        ).order_by("-inicio")[:200]
        self.fields["appointment"].required = False
        self.fields["pacote"].queryset = SessionPackage.objects.select_related(
            "patient"
        ).order_by("-criado_em")[:200]
        self.fields["pacote"].required = False
        self.fields["imposto"].required = False
        self.fields["conta"].required = False
        pc = Transaction.PLANO_CONTAS
        self.fields["conta"].choices = (
            [("", "— automático pela categoria —")]
            + [
                ("Receitas", [c for c in pc if c[0].startswith(("receita", "rendimento"))]),
                ("Despesas", [c for c in pc if not c[0].startswith(("receita", "rendimento"))]),
            ]
        )
        self.fields["descricao"].widget.attrs["list"] = "dl-desc"
        todas = Transaction.CATEGORIA_ENTRADA + [
            (c, f"(saída) {l}") for c, l in Transaction.CATEGORIA_SAIDA
        ]
        self.fields["categoria"].choices = todas
        # mapas p/ o JS filtrar categoria por tipo e sugerir descrição
        self.categorias_json = json.dumps(
            {
                "entrada": dict(Transaction.CATEGORIA_ENTRADA),
                "saida": dict(Transaction.CATEGORIA_SAIDA),
            }
        )
        self.sugestoes_json = json.dumps(SUGESTOES_DESCRICAO)
        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.setdefault("class", "form-select form-select-sm")
            elif isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.setdefault("class", "form-check-input")
            else:
                field.widget.attrs.setdefault("class", "form-control form-control-sm")

    def clean_categoria(self):
        tipo = self.cleaned_data.get("tipo") or (
            self.instance.tipo if self.instance.pk else "entrada"
        )
        categoria = self.cleaned_data.get("categoria")
        validas = (
            {c for c, _ in Transaction.CATEGORIA_ENTRADA}
            if tipo == "entrada"
            else {c for c, _ in Transaction.CATEGORIA_SAIDA}
        )
        if categoria and categoria not in validas:
            raise forms.ValidationError(
                "Categoria incompatível com o tipo — salve o tipo primeiro e "
                "depois ajuste a categoria."
            )
        return categoria

    def save(self, commit=True):
        from core.models import Setting

        instance = super().save(commit=False)
        if instance.taxa is None:
            instance.taxa = 0
        if instance.imposto is None:
            instance.imposto = 0
        if instance.tipo == "saida" and instance.categoria not in dict(
            Transaction.CATEGORIA_SAIDA
        ):
            instance.categoria = "outro"
        if instance.tipo == "entrada" and instance.categoria not in dict(
            Transaction.CATEGORIA_ENTRADA
        ):
            instance.categoria = "outro"
        # provisiona imposto automaticamente sobre entradas efetivadas
        if (
            instance.tipo == "entrada"
            and instance.status == "efetivado"
            and not instance.imposto
            and instance.valor
        ):
            try:
                pct = float(Setting.get("FINANCEIRO_IMPOSTO_PCT", "0") or 0)
            except ValueError:
                pct = 0
            if pct > 0:
                instance.imposto = (instance.valor * pct / 100).quantize(
                    decimal.Decimal("0.01")
                )
        if commit:
            instance.save()
        return instance

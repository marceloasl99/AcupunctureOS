from decimal import Decimal

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from core.models import Setting

from . import custos as custos_svc
from .models import CustoFixo, Material, Movimentacao


class MaterialForm(forms.ModelForm):
    class Meta:
        model = Material
        fields = [
            "nome", "categoria", "unidade", "estoque_atual", "consumo_semanal",
            "uso_por_sessao", "qtd_por_uso", "estoque_minimo", "fornecedor", "prazo_entrega_dias",
            "custo_unitario", "observacoes", "mostrar_atendimento", "ativo",
        ]
        widgets = {"observacoes": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.setdefault("class", "form-check-input")
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs.setdefault("class", "form-select form-select-sm")
            else:
                field.widget.attrs.setdefault("class", "form-control form-control-sm")


class MovimentacaoForm(forms.ModelForm):
    class Meta:
        model = Movimentacao
        fields = ["material", "tipo", "quantidade", "motivo", "data"]
        widgets = {"data": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["material"].queryset = Material.objects.filter(ativo=True)
        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.setdefault("class", "form-select form-select-sm")
            else:
                field.widget.attrs.setdefault("class", "form-control form-control-sm")


@login_required
def estoque_list(request):
    from django.utils import timezone

    cat = request.GET.get("cat", "")
    qs = Material.objects.filter(ativo=True).prefetch_related("movimentacoes")
    if cat in dict(Material.CATEGORIAS):
        qs = qs.filter(categoria=cat)
    mats = list(qs)
    custo_sessao_total = sum(
        (m.custo_sessao for m in mats if m.custo_sessao is not None),
        start=Decimal("0"),
    )
    return render(
        request,
        "estoque/list.html",
        {
            "materiais": mats,
            "hoje": timezone.localdate(),
            "custo_sessao_total": custo_sessao_total,
            "categorias": Material.CATEGORIAS,
            "cat_atual": cat,
        },
    )


@login_required
def material_create(request):
    if request.method == "POST":
        form = MaterialForm(request.POST)
        if form.is_valid():
            mat = form.save()
            messages.success(request, f"Material '{mat.nome}' cadastrado.")
            return redirect("estoque_list")
    else:
        form = MaterialForm()
    return render(
        request,
        "estoque/form.html",
        {"form": form, "title": "Novo material"},
    )


@login_required
def material_edit(request, pk):
    mat = get_object_or_404(Material, pk=pk)
    if request.method == "POST":
        form = MaterialForm(request.POST, instance=mat)
        if form.is_valid():
            form.save()
            messages.success(request, f"Material '{mat.nome}' atualizado.")
            return redirect("estoque_list")
    else:
        form = MaterialForm(instance=mat)
    return render(
        request,
        "estoque/form.html",
        {"form": form, "title": f"Editar — {mat.nome}", "material": mat},
    )


@login_required
def movimentacao_create(request):
    material_id = request.GET.get("material") or request.POST.get("material")
    if request.method == "POST":
        form = MovimentacaoForm(request.POST)
        if form.is_valid():
            mov = form.save()
            messages.success(request, f"Movimentação registrada: {mov}.")
            return redirect("estoque_list")
    else:
        initial = {"material": material_id} if material_id else {}
        form = MovimentacaoForm(initial=initial)
    return render(
        request,
        "estoque/mov.html",
        {"form": form, "title": "Nova movimentação"},
    )


class CustoFixoForm(forms.ModelForm):
    valor = forms.CharField(label="valor (R$)", required=True)

    class Meta:
        model = CustoFixo
        fields = ["nome", "categoria", "tipo", "valor", "observacao", "ativo"]
        widgets = {
            "nome": forms.TextInput(attrs={"list": "dl-custos", "placeholder": "Ex.: Aluguel sala 2", "class": "form-control form-control-sm", "id": "id_custo_nome"}),
            "categoria": forms.Select(attrs={"class": "form-select form-select-sm", "id": "id_custo_cat"}),
            "tipo": forms.Select(attrs={"class": "form-select form-select-sm"}),
            "valor": forms.TextInput(attrs={"inputmode": "decimal", "placeholder": "0,00", "class": "form-control form-control-sm"}),
            "observacao": forms.TextInput(attrs={"class": "form-control form-control-sm", "placeholder": "Opcional"}),
            "ativo": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def clean_valor(self):
        raw = (self.cleaned_data.get("valor") or "").strip()
        if "," in raw:  # formato BR: 1.234,56 → 1234.56
            raw = raw.replace(".", "").replace(",", ".")
        try:
            v = Decimal(raw)
        except Exception:
            raise forms.ValidationError("Informe um valor válido (ex.: 150,00).")
        if v < 0:
            raise forms.ValidationError("Valor não pode ser negativo.")
        return v


@login_required
def custos(request):
    """Painel único de custos: fixos mensais, rateio por sessão e estimativa."""
    if request.method == "POST":
        acao = request.POST.get("acao")
        if acao == "salvar_custo":
            form = CustoFixoForm(request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, "Custo salvo.")
        elif acao == "excluir_custo":
            CustoFixo.objects.filter(pk=request.POST.get("pk")).delete()
            messages.success(request, "Custo removido.")
        elif acao == "sessoes_mes":
            v = request.POST.get("sessoes_mes", "").replace(",", ".").strip()
            try:
                if float(v) > 0:
                    Setting.set("CUSTO_SESSOES_MES", v, descricao="Sessões/mês p/ rateio de custos fixos")
                    messages.success(request, "Média de sessões/mês atualizada.")
            except ValueError:
                messages.error(request, "Valor inválido.")
        return redirect("custos")

    fixos = CustoFixo.objects.all()
    bd = custos_svc.breakdown_custo_sessao()
    return render(
        request,
        "estoque/custos.html",
        {
            "fixos": fixos,
            "fixos_mensal_total": custos_svc.fixos_mensais(),
            "custos_domicilio": custos_svc.custo_domicilio(),
            "form": CustoFixoForm(),
            "sessoes_mes_cfg": Setting.get("CUSTO_SESSOES_MES", ""),
            **bd,
        },
    )

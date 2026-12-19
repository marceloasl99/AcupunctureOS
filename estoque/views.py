from decimal import Decimal

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .models import Material, Movimentacao


class MaterialForm(forms.ModelForm):
    class Meta:
        model = Material
        fields = [
            "nome", "unidade", "estoque_atual", "consumo_semanal", "uso_por_sessao",
            "estoque_minimo", "fornecedor", "prazo_entrega_dias",
            "custo_unitario", "observacoes", "ativo",
        ]
        widgets = {"observacoes": forms.Textarea(attrs={"rows": 2})}


class MovimentacaoForm(forms.ModelForm):
    class Meta:
        model = Movimentacao
        fields = ["material", "tipo", "quantidade", "motivo", "data"]
        widgets = {"data": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["material"].queryset = Material.objects.filter(ativo=True)


@login_required
def estoque_list(request):
    from django.utils import timezone

    mats = list(Material.objects.filter(ativo=True).prefetch_related("movimentacoes"))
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

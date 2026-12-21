import datetime
import decimal
import json
from decimal import Decimal

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from agenda.models import Appointment
from core.models import Setting
from estoque import custos as custos_svc
from estoque.models import CustoFixo, Material, Movimentacao
from estoque.views import CustoFixoForm

from pacientes.models import Patient
from prontuario.models import SessionNote

from . import pagamentos
from .forms import TransactionForm
from .models import Plano, Transaction


def _periodo(mes_str):
    hoje = timezone.localdate()
    try:
        ano, mes = (int(p) for p in mes_str.split("-"))
        primeiro = datetime.date(ano, mes, 1)
    except (ValueError, TypeError, AttributeError):
        primeiro = hoje.replace(day=1)
    if primeiro.month == 12:
        proximo = primeiro.replace(year=primeiro.year + 1, month=1)
        anterior = primeiro.replace(year=primeiro.year - 1, month=12)
    else:
        proximo = primeiro.replace(month=primeiro.month + 1)
        anterior = primeiro - datetime.timedelta(days=1)
        anterior = anterior.replace(day=1)
    return primeiro, proximo, anterior.strftime("%Y-%m"), proximo.strftime("%Y-%m")


def _taxas_js() -> str:
    out = {}
    for gw in pagamentos.GATEWAYS:
        t = pagamentos.taxas_gateway(gw)
        out[gw["key"]] = {
            "credito": [float(t["credito"][0]), float(t["credito"][1])],
            "debito": [float(t["debito"][0]), float(t["debito"][1])],
            "pix": [float(t["pix"][0]), float(t["pix"][1])],
        }
    return json.dumps(out)


def _sums(qs):
    return qs.aggregate(
        entradas=Sum("valor", filter=Q(tipo="entrada", status="efetivado")),
        entradas_prev=Sum("valor", filter=Q(tipo="entrada", status="previsto")),
        saidas=Sum("valor", filter=Q(tipo="saida", status="efetivado")),
        saidas_prev=Sum("valor", filter=Q(tipo="saida", status="previsto")),
        taxas=Sum("taxa"),
        impostos=Sum("imposto"),
    )


@login_required
def financeiro_dashboard(request):
    primeiro, proximo, mes_ant, mes_prox = _periodo(request.GET.get("mes"))
    qs_mes = Transaction.objects.filter(data__gte=primeiro, data__lt=proximo)
    agg = _sums(qs_mes)

    entradas = agg["entradas"] or 0
    saidas = agg["saidas"] or 0
    saldo = entradas - saidas

    # por categoria (entradas efetivadas)
    por_categoria = []
    for cat, label in Transaction.CATEGORIA_ENTRADA:
        total = qs_mes.filter(tipo="entrada", categoria=cat, status="efetivado").aggregate(
            t=Sum("valor")
        )["t"] or 0
        if total:
            por_categoria.append({"label": label, "total": total})

    # sessões concluídas sem baixa financeira
    limite = timezone.localdate() - datetime.timedelta(days=30)
    pendentes_baixa = (
        Appointment.objects.filter(
            status="concluido",
            inicio__date__gte=limite,
            valor__gt=0,
            patient__isnull=False,
            transacoes__isnull=True,
        )
        .select_related("patient")
        .order_by("-inicio")[:20]
    )

    context = {
        "primeiro": primeiro,
        "mes": primeiro.strftime("%Y-%m"),
        "mes_ant": mes_ant,
        "mes_prox": mes_prox,
        "entradas": entradas,
        "entradas_prev": agg["entradas_prev"] or 0,
        "saidas": saidas,
        "saidas_prev": agg["saidas_prev"] or 0,
        "saldo": saldo,
        "taxas": agg["taxas"] or 0,
        "impostos": agg["impostos"] or 0,
        "por_categoria": por_categoria,
        "pendentes_baixa": pendentes_baixa,
        "cobrancas_pendentes": SessionNote.objects.filter(
            cobranca_pendente=True
        ).select_related("patient", "appointment").order_by("-data", "-criado_em")[:20],
        "ultimas": Transaction.objects.select_related(
            "patient", "appointment", "pacote"
        )[:15],
        "gateways": pagamentos.GATEWAYS,
        "taxas_js": _taxas_js(),
    }
    return render(request, "financeiro/dashboard.html", context)


@login_required
def transaction_list(request):
    qs = Transaction.objects.select_related("patient", "appointment", "pacote")
    tipo = request.GET.get("tipo", "")
    status = request.GET.get("status", "")
    mes = request.GET.get("mes", "")
    if tipo in ("entrada", "saida"):
        qs = qs.filter(tipo=tipo)
    if status in ("previsto", "efetivado", "cancelado"):
        qs = qs.filter(status=status)
    if mes:
        try:
            primeiro = datetime.date.fromisoformat(mes + "-01")
            qs = qs.filter(data__gte=primeiro, data__lt=_proximo_mes(primeiro))
        except ValueError:
            pass
    return render(request, "financeiro/list.html", {"transactions": qs, "mes": mes})


def _proximo_mes(d):
    if d.month == 12:
        return d.replace(year=d.year + 1, month=1)
    return d.replace(month=d.month + 1)


@login_required
def transaction_create(request):
    form = TransactionForm(request.POST or None)
    # pré-preenchimento via GET (ex.: baixa de sessão)
    if request.method == "GET":
        for campo in ("tipo", "patient", "appointment", "pacote", "valor", "descricao", "status"):
            if request.GET.get(campo):
                form.initial[campo] = request.GET[campo]
        appt_id = request.GET.get("appointment")
        if appt_id:
            try:
                appt = Appointment.objects.select_related("patient").get(pk=appt_id)
                form.initial["patient"] = appt.patient
                form.initial["valor"] = appt.valor
                form.initial["descricao"] = f"Sessão {appt.inicio:%d/%m/%Y} — {appt.paciente_nome}"
                form.initial["data"] = appt.inicio.date()
            except Appointment.DoesNotExist:
                pass
    if request.method == "POST" and form.is_valid():
        tx = form.save()
        messages.success(request, "Transação registrada.")
        return redirect("financeiro_dashboard")
    return render(request, "financeiro/form.html", {"form": form, "title": "Nova transação"})


@login_required
def transaction_edit(request, pk):
    tx = get_object_or_404(Transaction, pk=pk)
    form = TransactionForm(request.POST or None, instance=tx)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Transação atualizada.")
        return redirect("transaction_list")
    return render(
        request,
        "financeiro/form.html",
        {"form": form, "title": f"Editar — {tx.descricao}", "tx": tx},
    )


@login_required
def transaction_delete(request, pk):
    tx = get_object_or_404(Transaction, pk=pk)
    if request.method == "POST":
        tx.delete()
        messages.success(request, "Transação removida.")
    # volta para a tela de origem (ex.: edição do atendimento) se houver
    return redirect(request.META.get("HTTP_REFERER") or "transaction_list")


@login_required
def custos_fixos(request):
    """Aba do financeiro: gestão de custos fixos (mensais e domicílio)."""
    if request.method == "POST":
        acao = request.POST.get("acao")
        if acao == "salvar_custo":
            form = CustoFixoForm(request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, "Custo salvo.")
            else:
                messages.error(request, "Verifique os campos do custo.")
        elif acao == "excluir_custo":
            CustoFixo.objects.filter(pk=request.POST.get("pk")).delete()
            messages.success(request, "Custo removido.")
        return redirect("financeiro_custos_fixos")

    fixos = list(CustoFixo.objects.all())
    grupos = {}
    for c in fixos:
        grupos.setdefault(c.categoria, []).append(c)
    grupos_lista = [
        (cat, label, grupos[cat])
        for cat, label in CustoFixo.CATEGORIAS
        if cat in grupos
    ]
    # categoria fora da lista (legado) vai para o fim
    conhecidas = {c for c, _ in CustoFixo.CATEGORIAS}
    for cat, itens in grupos.items():
        if cat not in conhecidas:
            grupos_lista.append((cat, cat, itens))
    return render(
        request,
        "financeiro/custos_fixos.html",
        {
            "fixos": fixos,
            "grupos_lista": grupos_lista,
            "categorias": CustoFixo.CATEGORIAS,
            "sugestoes": [
                ("Aluguel do consultório", "aluguel"),
                ("Condomínio", "condominio"),
                ("Energia elétrica", "energia"),
                ("Conta de água", "agua"),
                ("Internet fibra", "internet"),
                ("Combustível / app de corrida", "transporte"),
                ("Software / ferramentas", "software"),
                ("VPS — servidor AcupunctureOS", "infra_sistema"),
                ("Mensalidade de suporte do sistema", "suporte"),
                ("Pessoal / terceirizados", "pessoal"),
            ],
            "total_mensal": sum((c.valor_mensal for c in fixos if c.ativo), Decimal("0")),
            "total_domicilio": sum(
                (c.valor for c in fixos if c.ativo and c.tipo == "domicilio"),
                Decimal("0"),
            ),
            "total_pontual": sum(
                (c.valor for c in fixos if c.ativo and c.tipo == "pontual"),
                Decimal("0"),
            ),
            "form": CustoFixoForm(),
        },
    )


@login_required
def insumos(request):
    """Aba do financeiro: materiais de consumo + compra integrada.

    Registrar compra aqui faz 3 coisas de uma vez: dá entrada no estoque
    (Movimentacao), lança a saída financeira (Transaction categoria=material)
    e atualiza o custo unitário do material.
    """
    if request.method == "POST":
        acao = request.POST.get("acao")
        if acao == "comprar":
            try:
                material = Material.objects.get(pk=request.POST.get("material"))
                qtd = Decimal(str(request.POST.get("quantidade", "0")).replace(",", "."))
                custo = Decimal(
                    str(request.POST.get("custo_unit", "0")).replace(",", ".")
                )
                if qtd <= 0:
                    raise ValueError("quantidade")
            except (Material.DoesNotExist, ValueError, decimal.InvalidOperation):
                messages.error(request, "Dados da compra inválidos.")
                return redirect("financeiro_insumos")

            data = request.POST.get("data") or timezone.localdate().isoformat()
            metodo = request.POST.get("metodo") or "pix"
            total = (qtd * custo).quantize(Decimal("0.01"))

            Movimentacao.objects.create(
                material=material,
                tipo="entrada",
                quantidade=qtd,
                motivo="Compra (financeiro)",
                data=data,
            )
            Transaction.objects.create(
                tipo="saida",
                categoria="material",
                descricao=f"Compra: {material.nome}",
                valor=total,
                metodo=metodo if metodo in dict(Transaction.METODO_CHOICES) else "outro",
                status="efetivado",
                data=data,
                observacoes=f"{qtd} {material.get_unidade_display()} × R$ {custo} = R$ {total}",
            )
            if custo > 0:
                material.custo_unitario = custo
                material.save(update_fields=["custo_unitario"])
            messages.success(
                request,
                f"Compra registrada: {qtd} {material.nome} — saída de R$ {total} no financeiro.",
            )
        return redirect("financeiro_insumos")

    mats = Material.objects.filter(ativo=True)
    custo_insumos_sessao, itens = custos_svc.insumos_por_sessao()
    return render(
        request,
        "financeiro/insumos.html",
        {
            "materiais": mats,
            "itens_custo": itens,
            "custo_insumos_sessao": custo_insumos_sessao,
            "metodos": Transaction.METODO_CHOICES,
        },
    )


@login_required
def settings_financeiro(request):
    if request.method == "POST":
        pct = request.POST.get("imposto_pct", "").replace(",", ".").strip()
        try:
            float(pct)
        except ValueError:
            pct = "0"
        Setting.set(
            "FINANCEIRO_IMPOSTO_PCT",
            pct,
            descricao="Percentual de imposto provisionado sobre entradas",
        )
        messages.success(request, "Percentual de imposto salvo.")
        return redirect("financeiro_dashboard")
    return redirect("financeiro_dashboard")


@login_required
def cobranca_link(request, pk):
    """Gera link de pagamento do atendimento via API do gateway configurado."""
    from . import cobrancas
    from django.http import JsonResponse

    appt = get_object_or_404(Appointment, pk=pk)
    try:
        res = cobrancas.gerar_link(appt)
        return JsonResponse({"ok": True, **res})
    except cobrancas.ErroCobranca as e:
        return JsonResponse({"ok": False, "erro": str(e)})
    except Exception as e:  # noqa: BLE001
        return JsonResponse({"ok": False, "erro": f"Erro inesperado: {e}"})


class PlanoForm(forms.ModelForm):
    class Meta:
        model = Plano
        fields = ["nome", "tipo", "total_sessoes", "valor", "observacao", "ordem", "ativo"]
        widgets = {
            "nome": forms.TextInput(attrs={"placeholder": "Ex.: Pacote 10 sessões", "class": "form-control form-control-sm"}),
            "tipo": forms.Select(attrs={"class": "form-select form-select-sm"}),
            "total_sessoes": forms.NumberInput(attrs={"class": "form-control form-control-sm", "min": 1, "max": 200}),
            "valor": forms.TextInput(attrs={"class": "form-control form-control-sm", "placeholder": "0,00", "inputmode": "decimal"}),
            "observacao": forms.TextInput(attrs={"class": "form-control form-control-sm"}),
            "ordem": forms.NumberInput(attrs={"class": "form-control form-control-sm", "min": 0}),
            "ativo": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def clean_valor(self):
        raw = (self.cleaned_data.get("valor") or "").strip()
        if not raw:
            return None
        if "," in raw:
            raw = raw.replace(".", "").replace(",", ".")
        try:
            v = Decimal(raw)
        except Exception:
            raise forms.ValidationError("Valor inválido (ex.: 450,00).")
        if v < 0:
            raise forms.ValidationError("Valor não pode ser negativo.")
        return v


@login_required
def planos(request):
    """Aba do financeiro: modelos de pacotes de sessões (4x, 10x…) e convênios."""
    from .models import Plano

    if request.method == "POST":
        acao = request.POST.get("acao")
        if acao in ("salvar", "editar"):
            pk = request.POST.get("pk") if acao == "editar" else None
            form = PlanoForm(request.POST, instance=Plano.objects.filter(pk=pk).first() if pk else None)
            if form.is_valid():
                form.save()
                messages.success(request, "Plano salvo.")
            else:
                messages.error(request, "Verifique os campos do plano.")
        elif acao == "excluir":
            Plano.objects.filter(pk=request.POST.get("pk")).delete()
            messages.success(request, "Plano removido.")
        return redirect("financeiro_planos")

    itens = list(Plano.objects.all())
    return render(
        request,
        "financeiro/planos.html",
        {
            "planos": itens,
            "form": PlanoForm(),
            "total_particular": sum(
                (p.valor for p in itens if p.ativo and p.tipo == "particular" and p.valor),
                Decimal("0"),
            ),
        },
    )

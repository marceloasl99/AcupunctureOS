import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from agenda.models import Appointment
from core.models import Setting

from .forms import TransactionForm
from .models import Transaction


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
        "ultimas": Transaction.objects.select_related(
            "patient", "appointment", "pacote"
        )[:15],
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
    return redirect("transaction_list")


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

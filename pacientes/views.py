import re
import unicodedata

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from django.db import models
from django.db.models import Count, F, Min, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.db.models import OuterRef, Subquery
from django.utils import timezone

from agenda.models import Appointment, SessionPackage
from financeiro.models import Transaction
from prontuario.models import Anamnesis, SessionNote, TreatmentPlan

from .forms import PatientForm
from .models import Patient

ORDENACOES = {
    "nome": "nome",
    "cadastro": "-criado_em",
    "prox_consulta": "prox_consulta",
    "sessoes": "-sessoes_count",
    "pacote": "-pacote_usadas",
}


def _subquery_por_paciente(queryset, agregado, campo="patient"):
    """Subquery escalar: agrega por paciente sem fan-out de JOINs."""
    return Subquery(
        queryset.filter(**{campo: OuterRef("pk")})
        .values(campo)
        .annotate(_agg=agregado)
        .values("_agg")[:1]
    )


def _pacientes_anotados():
    """Queryset base com anotações para a listagem (sessões, pacote, pagamento).

    Tudo via subquery escalar para evitar contagem/soma inflada por JOINs
    cruzados entre sessoes, appointments e transacoes.
    """
    agora = timezone.now()

    sessoes_sq = _subquery_por_paciente(
        SessionNote.objects.all(), Count("id")
    )
    prox_sq = _subquery_por_paciente(
        Appointment.objects.filter(
            status__in=Appointment.STATUS_ATIVOS, inicio__gte=agora
        ),
        Min("inicio"),
    )
    entradas = Transaction.objects.filter(patient=OuterRef("pk"), tipo="entrada")
    pago_sq = _subquery_por_paciente(
        entradas.filter(status="efetivado"), Sum("valor")
    )
    previsto_sq = _subquery_por_paciente(
        entradas.filter(status="previsto"), Sum("valor")
    )
    pacote_qs = SessionPackage.objects.filter(
        patient=OuterRef("pk"), status__in=["ativo", "esgotado"]
    ).order_by("-criado_em")

    return Patient.objects.annotate(
        sessoes_count=Coalesce(sessoes_sq, Value(0)),
        prox_consulta=prox_sq,
        pago_total=Coalesce(
            pago_sq, Value(0, output_field=models.DecimalField(max_digits=12, decimal_places=2))
        ),
        previsto_total=Coalesce(
            previsto_sq, Value(0, output_field=models.DecimalField(max_digits=12, decimal_places=2))
        ),
        pacote_total=Subquery(pacote_qs.values("total_sessoes")[:1]),
        pacote_usadas=Subquery(pacote_qs.values("sessoes_usadas")[:1]),
        pacote_status=Subquery(pacote_qs.values("status")[:1]),
        pacote_restante=F("pacote_total") - F("pacote_usadas"),
    )


def _sem_acento(s):
    """Normaliza string para busca: minúsculas, sem acentos."""
    return (
        unicodedata.normalize("NFKD", s or "")
        .encode("ascii", "ignore")
        .decode()
        .lower()
    )


def _digitos(s):
    return re.sub(r"\D", "", s or "")


@login_required
def patient_list(request):
    q = request.GET.get("q", "").strip()
    ordenacao = request.GET.get("ord", "nome")
    pagamento = request.GET.get("pagamento", "")
    pacote_f = request.GET.get("pacote", "")

    qs = _pacientes_anotados()

    # filtro de situação de pagamento
    if pagamento == "pendente":
        qs = qs.filter(previsto_total__gt=0)
    elif pagamento == "quitado":
        qs = qs.filter(previsto_total=0, pago_total__gt=0)
    elif pagamento == "sem_lancamento":
        qs = qs.filter(pago_total=0, previsto_total=0)

    # filtro de pacote
    if pacote_f == "ativo":
        qs = qs.filter(pacote_status="ativo")
    elif pacote_f == "esgotado":
        qs = qs.filter(pacote_status="esgotado")
    elif pacote_f == "sem":
        qs = qs.filter(pacote_status__isnull=True)

    # ordenação
    campo = ORDENACOES.get(ordenacao, "nome")
    if ordenacao == "prox_consulta":
        from django.db.models import F

        qs = qs.order_by(F("prox_consulta").asc(nulls_last=True), "nome")
    else:
        qs = qs.order_by(campo, "nome")

    # busca por nome/telefone ignorando acentos e pontuação (após ordenar)
    if q:
        qn = _sem_acento(q)
        qd = _digitos(q)
        qs = [
            p
            for p in qs
            if qn in _sem_acento(p.nome)
            or (qd and qd in _digitos(p.telefone))
        ]

    context = {
        "patients": qs,
        "q": q,
        "ord": ordenacao,
        "pagamento": pagamento,
        "pacote_f": pacote_f,
        "ordenacoes": [
            ("nome", "Nome A–Z"),
            ("cadastro", "Mais recentes"),
            ("prox_consulta", "Próxima consulta"),
            ("sessoes", "Mais sessões"),
            ("pacote", "Pacote (uso)"),
        ],
        "pagamento_choices": [
            ("", "Todos"),
            ("quitado", "Em dia (pagou)"),
            ("pendente", "A receber"),
            ("sem_lancamento", "Sem lançamentos"),
        ],
        "pacote_choices": [
            ("", "Todos"),
            ("ativo", "Pacote ativo"),
            ("esgotado", "Pacote esgotado"),
            ("sem", "Sem pacote"),
        ],
    }
    # HTMX: retorna só o partial da tabela para atualização ao vivo
    if request.headers.get("HX-Request"):
        return render(request, "pacientes/_table.html", context)
    return render(request, "pacientes/list.html", context)


@login_required
def patient_create(request):
    form = PatientForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        patient = form.save()
        messages.success(request, f"Paciente {patient.nome} cadastrado.")
        return redirect("patient_detail", pk=patient.pk)
    return render(request, "pacientes/form.html", {"form": form, "title": "Novo paciente"})


@login_required
def patient_edit(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    form = PatientForm(request.POST or None, instance=patient)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Paciente atualizado.")
        return redirect("patient_detail", pk=patient.pk)
    return render(
        request,
        "pacientes/form.html",
        {"form": form, "title": f"Editar — {patient.nome}", "patient": patient},
    )


@login_required
def patient_detail(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    eva_pontos = list(patient.sessoes.exclude(eva_dor__isnull=True).order_by("data"))
    from estoque.custos import breakdown_custo_sessao

    custo_est = breakdown_custo_sessao()
    custo_sessao = patient.custo_sessao_manual or custo_est["total"]
    pacote_ativo = next(
        (p for p in patient.pacotes.all() if p.status == "ativo"), None
    )
    custo_pacote = (
        custo_sessao * pacote_ativo.sessoes_restantes if pacote_ativo else None
    )
    context = {
        "patient": patient,
        "custo_est": custo_est,
        "custo_sessao": custo_sessao,
        "pacote_ativo": pacote_ativo,
        "custo_pacote": custo_pacote,
        "eva_pontos": eva_pontos,
        "anamneses": patient.anamneses.all()[:10],
        "sessoes": patient.sessoes.all()[:20],
        "planos": patient.planos.all()[:5],
        "appointments": patient.appointments.select_related("pacote").order_by("-inicio")[:15],
        "pacotes": patient.pacotes.all(),
        "consents": patient.consents.all(),
        "ai_runs": patient.ai_runs.all()[:10],
        "transacoes": patient.transacoes.order_by("-data")[:10],
        "total_pago": patient.transacoes.filter(
            tipo="entrada", status="efetivado"
        ).aggregate(t=Sum("valor"))["t"]
        or 0,
        "total_previsto": patient.transacoes.filter(
            tipo="entrada", status="previsto"
        ).aggregate(t=Sum("valor"))["t"]
        or 0,
    }
    return render(request, "pacientes/detail.html", context)

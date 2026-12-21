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
from financeiro.models import Plano, Transaction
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
    # histórico de consumo por pacote (payload criptografado → filtra em Python)
    pacote_uso = {}
    for nota in patient.sessoes.all():
        pk_usado = (nota.payload or {}).get("pacote_usado")
        if pk_usado:
            pacote_uso.setdefault(int(pk_usado), []).append(nota.data)
    for lst in pacote_uso.values():
        lst.sort(reverse=True)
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
        "pacote_uso": pacote_uso,
        "cobrancas_pendentes": patient.sessoes.filter(
            cobranca_pendente=True
        ).select_related("appointment").order_by("-data", "-criado_em"),
        "pacotes_ativos": patient.pacotes.filter(status="ativo"),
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
        "categorias_entrada": Transaction.CATEGORIA_ENTRADA,
        "planos_sessao": list(Plano.objects.filter(ativo=True)),
        "categorias_saida": Transaction.CATEGORIA_SAIDA,
        "metodos": Transaction.METODO_CHOICES,
        "status_tx": Transaction.STATUS_CHOICES,
    }
    return render(request, "pacientes/detail.html", context)


def _parse_valor(raw):
    """'1.234,56' ou '1234.56' → Decimal; '' → None."""
    from decimal import Decimal, InvalidOperation

    raw = (raw or "").strip()
    if not raw:
        return None
    if "," in raw:
        raw = raw.replace(".", "").replace(",", ".")
    try:
        return Decimal(raw)
    except InvalidOperation:
        return None


@login_required
def patient_package(request, pk):
    """Cria pacote de sessões ou cancela um existente (modal da ficha)."""
    patient = get_object_or_404(Patient, pk=pk)
    if request.method != "POST":
        return redirect("patient_detail", pk=pk)

    if request.POST.get("acao") == "cancelar":
        pac = get_object_or_404(
            SessionPackage, pk=request.POST.get("pacote"), patient=patient
        )
        pac.status = "cancelado"
        pac.save(update_fields=["status"])
        messages.success(request, f"Pacote de {pac.total_sessoes} sessões cancelado.")
        return redirect("patient_detail", pk=pk)

    try:
        total = int(request.POST.get("total_sessoes") or 0)
    except ValueError:
        total = 0
    if total <= 0 or total > 200:
        messages.error(request, "Informe um total de sessões válido (1–200).")
        return redirect("patient_detail", pk=pk)
    valor = _parse_valor(request.POST.get("valor_total"))
    validade = request.POST.get("validade") or None
    if validade:
        try:
            timezone.datetime.strptime(validade, "%Y-%m-%d")
        except ValueError:
            validade = None
    pac = SessionPackage.objects.create(
        patient=patient,
        total_sessoes=total,
        valor_total=valor,
        validade=validade,
        observacoes=request.POST.get("observacoes", "").strip(),
    )
    # compra do plano → entrada prevista no financeiro (confirmar recebimento depois)
    if valor:
        Transaction.objects.create(
            tipo="entrada",
            categoria="pacote",
            descricao=f"Pacote {total} sessões — {patient.nome}",
            valor=valor,
            metodo="outro",
            status="previsto",
            data=timezone.localdate(),
            patient=patient,
            pacote=pac,
        )
    messages.success(request, f"Pacote de {total} sessões criado para {patient.nome}.")
    return redirect("patient_detail", pk=pk)


@login_required
def patient_lancar(request, pk):
    """Lançamento rápido de entrada/saída na ficha do paciente (modal)."""
    patient = get_object_or_404(Patient, pk=pk)
    if request.method != "POST":
        return redirect("patient_detail", pk=pk)

    tipo = request.POST.get("tipo", "entrada")
    if tipo not in ("entrada", "saida"):
        tipo = "entrada"
    valor = _parse_valor(request.POST.get("valor"))
    if valor is None or valor <= 0:
        messages.error(request, "Informe um valor válido.")
        return redirect("patient_detail", pk=pk)
    grupo = Transaction.CATEGORIA_ENTRADA if tipo == "entrada" else Transaction.CATEGORIA_SAIDA
    categoria = request.POST.get("categoria") or grupo[0][0]
    if categoria not in dict(grupo):
        categoria = grupo[0][0]
    metodo = request.POST.get("metodo") or "pix"
    if metodo not in dict(Transaction.METODO_CHOICES):
        metodo = "pix"
    status = request.POST.get("status") or "efetivado"
    if status not in dict(Transaction.STATUS_CHOICES):
        status = "efetivado"
    try:
        data = timezone.datetime.strptime(
            request.POST.get("data") or timezone.localdate().isoformat(), "%Y-%m-%d"
        ).date()
    except ValueError:
        data = timezone.localdate()
    descricao = request.POST.get("descricao", "").strip()
    Transaction.objects.create(
        tipo=tipo,
        categoria=categoria,
        descricao=descricao,
        valor=valor,
        metodo=metodo,
        status=status,
        data=data,
        patient=patient,
    )
    messages.success(request, f"Lançamento de R$ {valor} registrado ({patient.nome}).")
    return redirect("patient_detail", pk=pk)


@login_required
def patient_cobranca(request, pk, note_pk):
    """Baixa financeira de um atendimento pendente (modal Liquidar)."""
    patient = get_object_or_404(Patient, pk=pk)
    note = get_object_or_404(patient.sessoes, pk=note_pk)
    if request.method != "POST":
        return redirect("patient_detail", pk=pk)

    cobr_tipo = request.POST.get("cobr_tipo", "pendente")
    pacote = None
    if cobr_tipo == "pacote":
        pacote = patient.pacotes.filter(
            pk=request.POST.get("cobr_pacote"), status="ativo"
        ).first()
        if not pacote:
            messages.error(request, "Escolha um pacote ativo.")
            return redirect("patient_detail", pk=pk)
    elif cobr_tipo in ("avulsa", "convenio"):
        valor = _parse_valor(request.POST.get("cobr_valor"))
        if not valor or valor <= 0:
            messages.error(request, "Informe um valor válido.")
            return redirect("patient_detail", pk=pk)
    cobr = {
        "tipo": cobr_tipo,
        "metodo": request.POST.get("cobr_metodo") or "pix",
        "status": request.POST.get("cobr_status") or "efetivado",
        "convenio": request.POST.get("cobr_convenio", "").strip(),
        "data": request.POST.get("cobr_data") or None,
    }
    if cobr_tipo in ("avulsa", "convenio"):
        cobr["valor"] = _parse_valor(request.POST.get("cobr_valor"))
    if cobr_tipo == "pacote" and pacote:
        cobr["pacote"] = pacote.pk

    from financeiro.cobrancas import lancar_cobranca_sessao
    lancar_cobranca_sessao(note, patient, note.appointment, cobr, pacote)
    messages.success(request, "Cobrança do atendimento registrada.")
    return redirect("patient_detail", pk=pk)


@login_required
def patient_custo(request, pk):
    """Ajusta o custo por sessão manual do paciente (modal)."""
    patient = get_object_or_404(Patient, pk=pk)
    if request.method != "POST":
        return redirect("patient_detail", pk=pk)
    raw = request.POST.get("custo_sessao_manual", "").strip()
    if not raw:
        patient.custo_sessao_manual = None
        patient.save(update_fields=["custo_sessao_manual"])
        messages.success(request, "Custo por sessão voltou para a estimativa automática.")
        return redirect("patient_detail", pk=pk)
    valor = _parse_valor(raw)
    if valor is None or valor < 0:
        messages.error(request, "Valor inválido — use formato 12,50 ou deixe vazio p/ automático.")
        return redirect("patient_detail", pk=pk)
    patient.custo_sessao_manual = valor
    patient.save(update_fields=["custo_sessao_manual"])
    messages.success(request, f"Custo por sessão definido: R$ {valor}.")
    return redirect("patient_detail", pk=pk)

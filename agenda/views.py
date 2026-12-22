import datetime

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import formats, timezone

from pacientes.models import Patient
from prontuario.models import SessionNote

from .models import Appointment, SessionPackage


class PackageForm(forms.ModelForm):
    class Meta:
        model = SessionPackage
        fields = ["total_sessoes", "valor_total", "validade", "observacoes"]
        widgets = {
            "validade": forms.DateInput(attrs={"type": "date"}),
            "observacoes": forms.Textarea(attrs={"rows": 2}),
        }


class AppointmentForm(forms.ModelForm):
    repetir_semanas = forms.IntegerField(
        label="Repetir semanalmente",
        required=False,
        min_value=0,
        max_value=52,
        initial=0,
        help_text="0 = consulta única. Ex.: 10 = série de 10 sessões semanais no mesmo horário.",
        widget=forms.NumberInput(attrs={"min": 0, "max": 52, "style": "width:90px"}),
    )

    class Meta:
        model = Appointment
        fields = [
            "patient",
            "nome_paciente_livre",
            "local",
            "inicio",
            "fim",
            "status",
            "valor",
            "pacote",
            "observacoes",
        ]
        widgets = {
            "inicio": forms.DateTimeInput(
                format="%Y-%m-%dT%H:%M",
                attrs={"type": "datetime-local", "class": "form-control form-control-sm"},
            ),
            "fim": forms.DateTimeInput(
                format="%Y-%m-%dT%H:%M",
                attrs={"type": "datetime-local", "class": "form-control form-control-sm"},
            ),
            "observacoes": forms.Textarea(attrs={"rows": 2, "class": "form-control form-control-sm"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        fmts = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"]
        self.fields["inicio"].input_formats = fmts
        self.fields["fim"].input_formats = fmts
        if self.instance.pk:
            # recorrência só na criação; edição é unitária
            self.fields.pop("repetir_semanas", None)
        self.fields["patient"].queryset = Patient.objects.filter(ativo=True)
        self.fields["patient"].required = False
        pacote_qs = SessionPackage.objects.filter(
            status="ativo", patient__isnull=False
        ).select_related("patient")
        patient_id = (
            self.data.get("patient")
            if self.is_bound
            else (
                self.instance.patient_id
                if self.instance.pk and self.instance.patient_id
                else self.initial.get("patient")
            )
        )
        if hasattr(patient_id, "pk"):
            patient_id = patient_id.pk
        if patient_id:
            try:
                pid = int(patient_id)
                pacote_qs = pacote_qs.filter(patient_id=pid)
            except (TypeError, ValueError):
                pass
        if self.instance.pk and self.instance.pacote_id:
            pacote_qs = SessionPackage.objects.filter(
                pk=self.instance.pacote_id
            ) | pacote_qs
        self.fields["pacote"].queryset = pacote_qs.distinct()
        self.fields["pacote"].required = False
        self.fields["pacote"].empty_label = "— avulsa / sem pacote —"
        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.setdefault("class", "form-select form-select-sm")
            else:
                field.widget.attrs.setdefault("class", "form-control form-control-sm")

    def clean(self):
        cleaned = super().clean()
        inicio, fim = cleaned.get("inicio"), cleaned.get("fim")
        patient = cleaned.get("patient")
        pacote = cleaned.get("pacote")
        status = cleaned.get("status") or "agendado"
        if inicio and fim and fim <= inicio:
            self.add_error("fim", "O fim deve ser depois do início.")
        if inicio and not patient and not cleaned.get("nome_paciente_livre"):
            self.add_error("patient", "Selecione um paciente ou informe um nome.")
        if pacote and patient and pacote.patient_id != patient.pk:
            self.add_error(
                "pacote",
                f"Este pacote pertence a {pacote.patient.nome}, não a {patient.nome}.",
            )
        elif pacote and not patient:
            self.add_error(
                "pacote",
                "Selecione o paciente titular antes de vincular um pacote.",
            )
        if inicio and fim and status in Appointment.STATUS_ATIVOS:
            conflito = Appointment.objects.filter(
                periodo__overlap=(inicio, fim),
                status__in=Appointment.STATUS_ATIVOS,
            )
            if self.instance.pk:
                conflito = conflito.exclude(pk=self.instance.pk)
            if conflito.exists():
                self.add_error(
                    None,
                    f"Conflito de horário com: {conflito.first().paciente_nome} "
                    f"({conflito.first().inicio:%d/%m %H:%M}).",
                )
        return cleaned


STATUS_CORES = {
    "agendado": "#3b82f6",
    "confirmado": "#22c55e",
    "em_atendimento": "#f59e0b",
    "concluido": "#9ca3af",
    "faltou": "#ef4444",
    "cancelado": "#d1d5db",
    "remarcado": "#a855f7",
}

# janela horária default do grid (sobrescrita por Ajustes)
HORA_INI = 7
HORA_FIM = 22
PX_HORA = 64


def _bloco(a, hora_ini, hora_fim):
    """Posiciona o agendamento no grid de horas (top/height em px inteiros —
    floats renderizam com vírgula decimal em pt-br e quebram o CSS)."""
    ini = timezone.localtime(a.inicio)
    fim = timezone.localtime(a.fim)
    ini_min = ini.hour * 60 + ini.minute
    fim_min = fim.hour * 60 + fim.minute
    if fim_min <= ini_min:
        fim_min = ini_min + 30
    top = max(0, (ini_min - hora_ini * 60) / 60 * PX_HORA)
    height = max(
        24, min((hora_fim - hora_ini) * PX_HORA - top,
                (fim_min - ini_min) / 60 * PX_HORA)
    )
    return {
        "a": a,
        "top": int(round(top)),
        "height": int(round(height)),
        "hora": ini.strftime("%H:%M"),
        "duracao": round((fim_min - ini_min) / 60, 1),
        "cor": "#475569" if a.is_bloqueio else STATUS_CORES.get(a.status, "#3b82f6"),
        "hoje": timezone.localtime(a.inicio).date() == timezone.localdate(),
    }


def _limite_dia_local(d):
    """Retorna (datetime local ini, datetime local fim) do dia `d` — usar em
    filtros __gte/__lt para agrupar pelo dia no fuso local (não UTC)."""
    ini = timezone.make_aware(datetime.datetime.combine(d, datetime.time.min))
    return ini, ini + datetime.timedelta(days=1)


@login_required
def agenda(request):
    """Agenda visual: visão dia / semana / mês com navegação."""
    from core.models import Setting

    hoje = timezone.localdate()
    view = request.GET.get("view", "semana")
    if view not in ("dia", "semana", "mes"):
        view = "semana"
    try:
        ref = datetime.date.fromisoformat(request.GET.get("data", ""))
    except ValueError:
        ref = hoje

    # janela horária e fins de semana configuráveis em Ajustes
    hora_ini = int(Setting.get("AGENDA_HORA_INI", "7") or 7)
    hora_fim = int(Setting.get("AGENDA_HORA_FIM", "22") or 22)
    if hora_fim <= hora_ini:
        hora_fim = hora_ini + 1
    mostrar_fds = Setting.get("AGENDA_MOSTRAR_FDS", "0") == "1"

    def link(v, d):
        return f"?view={v}&data={d.isoformat()}"

    ctx = {
        "view": view,
        "hoje": hoje,
        "status_cores": STATUS_CORES,
        "status_choices": Appointment.STATUS_CHOICES,
        "grid_hora_ini": hora_ini,
        "grid_hora_fim": hora_fim,
        "grid_px_hora": PX_HORA,
        "grid_altura": (hora_fim - hora_ini) * PX_HORA,
        "horas": list(range(hora_ini, hora_fim)),
        "ref_iso": ref.isoformat(),
        "ref_curto": ref.strftime("%d/%m/%Y"),
        "fds_oculto": not mostrar_fds,
    }

    if view == "dia":
        ini_d, fim_d = _limite_dia_local(ref)
        appts = Appointment.objects.filter(
            inicio__gte=ini_d, inicio__lt=fim_d
        ).select_related("patient").order_by("inicio")
        ctx.update(
            titulo=formats.date_format(ref, r"l, d \d\e F"),
            titulo_curto=ref.strftime("%d/%m/%Y"),
            dias=[{"data": ref, "blocos": [_bloco(a, hora_ini, hora_fim) for a in appts]}],
            anterior=link(view, ref - datetime.timedelta(days=1)),
            proximo=link(view, ref + datetime.timedelta(days=1)),
            hoje_link=link(view, hoje),
            novo_link=f"{reverse('appointment_create')}?data={ref.isoformat()}",
        )

    elif view == "semana":
        seg = ref - datetime.timedelta(days=ref.weekday())
        fim_sem = seg + datetime.timedelta(days=7)
        ini_d, fim_d = _limite_dia_local(seg)[0], _limite_dia_local(fim_sem - datetime.timedelta(days=1))[1]
        appts = Appointment.objects.filter(
            inicio__gte=ini_d, inicio__lt=fim_d
        ).select_related("patient").order_by("inicio")
        datas_semana = [seg + datetime.timedelta(days=i) for i in range(7)]
        if not mostrar_fds:
            datas_semana = [d for d in datas_semana if d.weekday() < 5]
        por_dia = {d: [] for d in datas_semana}
        for a in appts:
            dia_local = timezone.localtime(a.inicio).date()
            if dia_local in por_dia:
                por_dia[dia_local].append(_bloco(a, hora_ini, hora_fim))
        dias = [
            {"data": d, "blocos": por_dia[d], "eh_hoje": d == hoje}
            for d in datas_semana
        ]
        ctx.update(
            titulo=f"Semana de {seg.strftime('%d/%m')} a {(fim_sem - datetime.timedelta(days=1)).strftime('%d/%m/%Y')}",
            dias=dias,
            anterior=link(view, seg - datetime.timedelta(days=7)),
            proximo=link(view, seg + datetime.timedelta(days=7)),
            hoje_link=link(view, hoje),
            novo_link=f"{reverse('appointment_create')}?data={seg.isoformat()}",
        )

    else:  # mês — tabela estilo calendário
        primeiro = datetime.date(ref.year, ref.month, 1)
        if primeiro.month == 12:
            proximo_m = primeiro.replace(year=primeiro.year + 1, month=1)
            anterior_m = primeiro.replace(month=11)
        else:
            proximo_m = primeiro.replace(month=primeiro.month + 1)
            anterior_m = primeiro - datetime.timedelta(days=1)
            anterior_m = anterior_m.replace(day=1)
        inicio_semana = primeiro - datetime.timedelta(days=primeiro.weekday())
        fim_cal = inicio_semana + datetime.timedelta(days=42)
        ini_d, fim_d = _limite_dia_local(inicio_semana)[0], _limite_dia_local(fim_cal - datetime.timedelta(days=1))[1]
        appts = Appointment.objects.filter(
            inicio__gte=ini_d, inicio__lt=fim_d
        ).select_related("patient")
        por_dia = {}
        for a in appts:
            por_dia.setdefault(timezone.localtime(a.inicio).date(), []).append(a)
        semanas = []
        dia = inicio_semana
        while dia < fim_cal:
            semana = []
            for _ in range(7):
                semana.append(
                    {
                        "data": dia,
                        "appointments": por_dia.get(dia, []),
                        "fora": dia.month != primeiro.month,
                        "passado": dia < hoje,
                        "fds": dia.weekday() >= 5,
                    }
                )
                dia += datetime.timedelta(days=1)
            semanas.append(semana)
        ctx.update(
            titulo=formats.date_format(primeiro, "F Y"),
            semanas=semanas,
            anterior=link("mes", anterior_m),
            proximo=link("mes", proximo_m),
            hoje_link=link("mes", hoje),
            novo_link=reverse("appointment_create"),
        )

    return render(request, "agenda/calendar.html", ctx)


def _resumo_paciente(patient):
    """Dict com resumo do paciente para o card lateral do form de agendamento."""
    if not patient:
        return None
    from django.utils import timezone as tz

    from pacientes.views import _pacientes_anotados

    p = _pacientes_anotados().get(pk=patient.pk)
    proximo = (
        Appointment.objects.filter(
            patient=patient,
            status__in=Appointment.STATUS_ATIVOS,
            inicio__gte=tz.now(),
        )
        .order_by("inicio")
        .values_list("inicio", flat=True)
        .first()
    )
    pacote_ativo = patient.pacotes.filter(status="ativo").order_by("-criado_em").first()
    pacotes_ativos = [
        {
            "id": pac.pk,
            "label": f"Pacote {pac.total_sessoes}x ({pac.sessoes_restantes} restante(s))",
        }
        for pac in patient.pacotes.filter(status="ativo").order_by("-criado_em")
    ]
    ultimo_valor = (
        Appointment.objects.filter(patient=patient, valor__gt=0)
        .order_by("-inicio")
        .values_list("valor", flat=True)
        .first()
    )

    if p.previsto_total > 0:
        pagamento = {"status": "pendente", "texto": f"A receber R$ {p.previsto_total}", "valor": float(p.previsto_total)}
    elif p.pago_total > 0:
        pagamento = {"status": "quitado", "texto": f"Em dia — R$ {p.pago_total} recebidos", "valor": float(p.pago_total)}
    else:
        pagamento = {"status": "sem", "texto": "Sem lançamentos", "valor": 0}

    return {
        "pk": patient.pk,
        "codigo": patient.codigo,
        "nome": patient.nome,
        "telefone": patient.telefone,
        "idade": patient.idade,
        "sessoes": int(p.sessoes_count),
        "pacote": (
            {
                "usadas": pacote_ativo.sessoes_usadas,
                "total": pacote_ativo.total_sessoes,
                "restante": pacote_ativo.total_sessoes - pacote_ativo.sessoes_usadas,
                "status": pacote_ativo.get_status_display(),
            }
            if pacote_ativo
            else None
        ),
        "pagamento": pagamento,
        "pacotes_ativos": pacotes_ativos,
        "ultimo_valor": str(ultimo_valor) if ultimo_valor is not None else "",
        "prox_consulta": proximo.isoformat() if proximo else None,
        "prox_consulta_label": (
            tz.localtime(proximo).strftime("%d/%m/%Y %H:%M") if proximo else ""
        ),
    }


@login_required
def patient_summary_api(request, pk):
    """JSON com resumo do paciente para o card lateral do formulário de agenda."""
    from django.http import JsonResponse

    patient = get_object_or_404(Patient, pk=pk)
    return JsonResponse(_resumo_paciente(patient))


def _criar_serie(form, semanas):
    """Cria N agendamentos semanais a partir do form (mesmo dia/horário).

    Ocorrências com conflito de horário são puladas e retornadas.
    """
    import uuid

    base = form.cleaned_data
    inicio0, fim0 = base["inicio"], base["fim"]
    duracao = fim0 - inicio0
    serie_id = str(uuid.uuid4())
    campos = {
        k: base[k]
        for k in (
            "patient", "nome_paciente_livre", "local", "status",
            "valor", "pacote", "observacoes",
        )
    }
    criados, pulados = [], []
    for i in range(semanas):
        ini = inicio0 + datetime.timedelta(weeks=i)
        fim = ini + duracao
        conflito = Appointment.objects.filter(
            periodo__overlap=(ini, fim),
            status__in=Appointment.STATUS_ATIVOS,
        ).exists()
        if conflito:
            pulados.append(ini.date())
            continue
        Appointment.objects.create(
            inicio=ini, fim=fim, origem="serie_semanal", serie_id=serie_id, **campos
        )
        criados.append(ini)
    return criados, pulados


@login_required
def appointment_create(request):
    initial = {}
    # ?data=2025-01-15&hora=14:00 → pré-preenche início/fim no dia e hora escolhidos
    data_str = request.GET.get("data")
    if data_str:
        try:
            d = datetime.date.fromisoformat(data_str)
            from core.models import Setting

            dur = int(Setting.get("SESSAO_DURACAO_MIN", "50") or 50)
            hora_t = datetime.time(9, 0)
            hora_str = (request.GET.get("hora") or "").strip()
            if hora_str and ":" in hora_str:
                hh, mm = (int(x) for x in hora_str.split(":", 1))
                hora_t = datetime.time(max(0, min(23, hh)), max(0, min(59, mm)))
            ini = timezone.make_aware(datetime.datetime.combine(d, hora_t))
            initial = {"inicio": ini, "fim": ini + datetime.timedelta(minutes=dur)}
        except (ValueError, TypeError):
            pass
    # ?patient=3 → pré-seleciona o paciente
    if request.GET.get("patient"):
        initial["patient"] = request.GET["patient"]
    form = AppointmentForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        semanas = int(form.cleaned_data.get("repetir_semanas") or 0)
        if semanas > 1:
            criados, pulados = _criar_serie(form, semanas)
            if criados:
                messages.success(
                    request,
                    f"Série criada: {len(criados)} agendamento(s) semanal(is) "
                    f"a partir de {criados[0]:%d/%m/%Y %H:%M}.",
                )
            if pulados:
                datas = ", ".join(d.strftime("%d/%m") for d in pulados)
                messages.warning(
                    request,
                    f"{len(pulados)} ocorrência(s) pulada(s) por conflito de "
                    f"horário: {datas}.",
                )
            return redirect("agenda")
        appt = form.save()
        messages.success(
            request, f"Agendamento criado: {appt.paciente_nome} em {appt.inicio:%d/%m %H:%M}."
        )
        return redirect("agenda")
    pid = form["patient"].value()
    resumo = _resumo_paciente(Patient.objects.filter(pk=pid).first() if pid else None)
    return render(
        request,
        "agenda/form.html",
        {"form": form, "title": "Novo agendamento", "resumo": resumo},
    )


@login_required
def appointment_edit(request, pk):
    appt = get_object_or_404(Appointment, pk=pk)
    form = AppointmentForm(request.POST or None, instance=appt)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Agendamento atualizado.")
        return redirect("agenda")
    resumo = _resumo_paciente(appt.patient)
    from financeiro import cobrancas
    from financeiro.models import Transaction

    # dados p/ card de link de pagamento
    digitos = "".join(c for c in (appt.patient.telefone if appt.patient else "") if c.isdigit())
    if digitos:
        if digitos.startswith("0"):
            digitos = digitos[1:]
        if not digitos.startswith("55") and len(digitos) <= 11:
            digitos = "55" + digitos
    gw_key = cobrancas.gateway_configurado()

    return render(
        request,
        "agenda/form.html",
        {
            "form": form,
            "title": f"Editar — {appt.paciente_nome}",
            "appointment": appt,
            "resumo": resumo,
            "custos_extra": Transaction.objects.filter(
                appointment=appt, tipo="saida"
            ).order_by("-criado_em"),
            "categorias_saida": Transaction.CATEGORIA_SAIDA,
            "metodos": Transaction.METODO_CHOICES,
            "cobranca_gateway": cobrancas.GATEWAYS[gw_key],
            "cobranca_pronto": bool(cobrancas.gateway_sigiloso(gw_key)),
            "patient_wa": digitos,
            "serie_futuros": (
                Appointment.objects.filter(
                    serie_id=appt.serie_id,
                    inicio__gte=appt.inicio,
                    status__in=Appointment.STATUS_ATIVOS,
                ).count()
                if appt.serie_id
                else 0
            ),
        },
    )


@login_required
def package_create(request, patient_id):
    patient = get_object_or_404(Patient, pk=patient_id)
    if request.method == "POST":
        form = PackageForm(request.POST)
        if form.is_valid():
            pac = form.save(commit=False)
            pac.patient = patient
            pac.save()
            messages.success(request, f"Pacote de {pac.total_sessoes} sessões criado.")
            return redirect("patient_detail", pk=patient.pk)
    else:
        form = PackageForm()
    return render(
        request,
        "agenda/package_form.html",
        {"form": form, "patient": patient, "title": f"Novo pacote — {patient.nome}"},
    )


@login_required
def appointment_custo(request, pk):
    """Lança custo extra de um atendimento (ex.: Uber p/ domicílio).

    Cria Transaction de saída vinculada à consulta e ao paciente — aparece
    no extrato financeiro e nos custos do atendimento.
    """
    from financeiro.models import Transaction

    appt = get_object_or_404(Appointment, pk=pk)
    if request.method != "POST":
        return redirect("appointment_edit", pk=pk)
    descricao = request.POST.get("descricao", "").strip()
    try:
        valor = float(str(request.POST.get("valor", "0")).replace(",", "."))
    except ValueError:
        valor = 0
    if not descricao or valor <= 0:
        messages.error(request, "Informe descrição e valor do custo extra.")
        return redirect("appointment_edit", pk=pk)
    categoria = request.POST.get("categoria") or "outro"
    if categoria not in dict(Transaction.CATEGORIA_SAIDA):
        categoria = "outro"
    metodo = request.POST.get("metodo") or "pix"
    if metodo not in dict(Transaction.METODO_CHOICES):
        metodo = "outro"
    Transaction.objects.create(
        tipo="saida",
        categoria=categoria,
        descricao=descricao,
        valor=valor,
        metodo=metodo,
        status="efetivado",
        data=request.POST.get("data") or timezone.localdate().isoformat(),
        patient=appt.patient,
        appointment=appt,
    )
    messages.success(request, f"Custo extra de R$ {valor:.2f} registrado.")
    return redirect("appointment_edit", pk=pk)


@login_required
def appointment_status(request, pk):
    appt = get_object_or_404(Appointment, pk=pk)
    novo = request.POST.get("status")
    if novo in dict(Appointment.STATUS_CHOICES):
        anterior = appt.status
        appt.status = novo
        appt.save(update_fields=["status", "atualizado_em"])
        if novo == "concluido" and anterior != "concluido" and appt.pacote:
            pacote = appt.pacote
            # não baixa de novo se o atendimento já consumiu este pacote
            ja_usado = any(
                (n.payload or {}).get("pacote_usado") == pacote.pk
                for n in SessionNote.objects.filter(appointment=appt)
            )
            if not ja_usado:
                pacote.sessoes_usadas += 1
                if pacote.sessoes_usadas >= pacote.total_sessoes:
                    pacote.status = "esgotado"
                pacote.save()
        messages.success(request, f"Status alterado para {appt.get_status_display()}.")
    return redirect("agenda")


@login_required
def cancelar_serie(request, pk):
    """Cancela esta e todas as ocorrências futuras ativas da mesma série recorrente."""
    appt = get_object_or_404(Appointment, pk=pk)
    if request.method == "POST" and appt.serie_id:
        qtd = Appointment.objects.filter(
            serie_id=appt.serie_id,
            inicio__gte=appt.inicio,
            status__in=Appointment.STATUS_ATIVOS,
        ).update(status="cancelado", atualizado_em=timezone.now())
        messages.success(request, f"Série cancelada: {qtd} agendamento(s) encerrado(s).")
    return redirect("agenda")


@login_required
def lista_espera_view(request):
    """Gerencia fila de espera e sugere encaixes para horários vagos."""
    from .models import ListaEspera

    if request.method == "POST":
        pid = request.POST.get("patient")
        patient = Patient.objects.filter(pk=pid, ativo=True).first()
        if not patient:
            messages.error(request, "Selecione um paciente válido.")
        else:
            ListaEspera.objects.create(
                patient=patient,
                turno=request.POST.get("turno") or "qualquer",
                dias_preferidos=request.POST.get("dias_preferidos", "").strip()[:100],
                observacoes=request.POST.get("observacoes", "").strip(),
            )
            messages.success(request, f"{patient.nome} adicionado à lista de espera.")
        return redirect("agenda_lista_espera")

    aguardando = ListaEspera.objects.filter(status="aguardando").select_related("patient")
    historico = ListaEspera.objects.exclude(status="aguardando").select_related("patient")[:20]
    return render(
        request,
        "agenda/lista_espera.html",
        {
            "aguardando": aguardando,
            "historico": historico,
            "pacientes": Patient.objects.filter(ativo=True).order_by("nome"),
            "turnos": ListaEspera.TURNO_CHOICES,
        },
    )


@login_required
def agenda_bloqueio(request):
    """Cria um bloqueio de horário (almoço, férias, curso) na agenda."""
    if request.method != "POST":
        return redirect("agenda")
    data_str = (request.POST.get("data") or "").strip()
    h_ini = (request.POST.get("hora_ini") or "").strip()
    h_fim = (request.POST.get("hora_fim") or "").strip()
    motivo = (request.POST.get("motivo") or "Horário bloqueado").strip()[:120]
    try:
        d = datetime.date.fromisoformat(data_str)
        hi_h, hi_m = (int(x) for x in h_ini.split(":", 1))
        hf_h, hf_m = (int(x) for x in h_fim.split(":", 1))
        ini = timezone.make_aware(datetime.datetime.combine(d, datetime.time(hi_h, hi_m)))
        fim = timezone.make_aware(datetime.datetime.combine(d, datetime.time(hf_h, hf_m)))
        if fim <= ini:
            raise ValueError("fim")
    except Exception:
        messages.error(request, "Informe data, hora inicial e hora final válidas.")
        return redirect("agenda")

    conflito = Appointment.objects.filter(
        periodo__overlap=(ini, fim),
        status__in=Appointment.STATUS_ATIVOS,
    ).first()
    if conflito:
        messages.error(
            request,
            f"Conflito com '{conflito.paciente_nome}' ({conflito.inicio:%d/%m %H:%M}).",
        )
        return redirect("agenda")

    Appointment.objects.create(
        inicio=ini,
        fim=fim,
        nome_paciente_livre=motivo,
        status="agendado",
        origem="bloqueio",
        is_bloqueio=True,
    )
    messages.success(request, f"Bloqueio criado: {motivo} ({d:%d/%m} {h_ini}–{h_fim}).")
    return redirect(f"{reverse('agenda')}?view=dia&data={d.isoformat()}")


@login_required
def lista_espera_status(request, pk):
    from .models import ListaEspera

    item = get_object_or_404(ListaEspera, pk=pk)
    if request.method == "POST":
        novo = request.POST.get("status")
        if novo in dict(ListaEspera.STATUS_CHOICES):
            item.status = novo
            item.save(update_fields=["status"])
            messages.success(request, f"Lista de espera atualizada: {item.get_status_display()}.")
    return redirect("agenda_lista_espera")

import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from django_q.tasks import async_task

from agenda.models import Appointment, SessionPackage
from estoque.models import Material
from financeiro.models import Transaction
from pacientes.models import Patient

from django.http import JsonResponse

from .forms import SessionNoteForm
from .models import Anamnesis, AtendimentoAberto, SessionNote, TreatmentPlan
from . import tasks as atendimento_tasks
from .roteiro import (
    get_nested,
    limpar_vazio,
    roteiro_para,
    set_nested,
    unset_nested,
    valor_campo,
)


@login_required
def index(request):
    """Prontuário não tem página própria — vive dentro da ficha do paciente."""
    return redirect("patient_list")


@login_required
def anamnesis_list(request, patient_pk):
    patient = get_object_or_404(Patient, pk=patient_pk)
    return render(
        request,
        "prontuario/anamnesis_list.html",
        {"patient": patient, "anamneses": patient.anamneses.all()},
    )


@login_required
def anamnesis_create(request, patient_pk):
    """Cria rascunho e redireciona para o roteiro guiado."""
    patient = get_object_or_404(Patient, pk=patient_pk)
    tipo = request.GET.get("tipo", "inicial")
    if tipo not in ("inicial", "retorno"):
        tipo = "inicial"
    ultima = patient.anamneses.order_by("-versao").first()
    appt_pk = request.GET.get("appointment")
    appointment = None
    if appt_pk:
        appointment = Appointment.objects.filter(
            pk=appt_pk, patient=patient
        ).first()
    anamnesis = Anamnesis.objects.create(
        patient=patient,
        tipo=tipo,
        versao=(ultima.versao + 1) if ultima else 1,
        appointment=appointment,
    )
    return redirect("anamnesis_wizard", pk=anamnesis.pk)


def _wizard_context(anamnesis):
    """Monta seções/campos do roteiro com valores iniciais do payload."""
    roteiro = roteiro_para(anamnesis.tipo)
    secoes = []
    for secao in roteiro:
        campos = []
        for campo in secao["campos"]:
            valor = get_nested(anamnesis.payload or {}, campo["chave"])
            if campo["tipo"] == "tri":
                valor = {True: "sim", False: "nao", None: ""}.get(valor, "")
            elif campo["tipo"] == "escala" and valor is not None:
                valor = str(valor)
            campos.append({**campo, "valor": valor or ""})
        secoes.append({**secao, "campos": campos})
    return secoes


@login_required
def anamnesis_wizard(request, pk):
    """Roteiro guiado: o profissional segue as perguntas e preenche campo a campo.

    Também aceita upload de áudio — a IA transcreve e estrutura por cima
    do que já foi preenchido manualmente.
    """
    anamnesis = get_object_or_404(
        Anamnesis.objects.select_related("patient", "appointment"), pk=pk
    )

    if request.method == "POST":
        modo_audio = request.POST.get("modo") == "audio"
        is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"
        arq_audio = request.FILES.get("audio")
        if arq_audio:
            if arq_audio.size == 0:
                if modo_audio and is_ajax:
                    return JsonResponse(
                        {
                            "ok": False,
                            "erro": "Áudio vazio (0 bytes) — verifique se o microfone está liberado e tente gravar novamente.",
                        },
                        status=400,
                    )
                messages.error(request, "Áudio vazio (0 bytes). Tente gravar novamente.")
                return redirect("anamnesis_wizard", pk=anamnesis.pk)
            if arq_audio.size > 25 * 1024 * 1024:
                if modo_audio and is_ajax:
                    return JsonResponse(
                        {"ok": False, "erro": "Áudio acima do limite de 25 MB."},
                        status=400,
                    )
                messages.error(request, "Áudio acima do limite de 25 MB.")
                return redirect("anamnesis_wizard", pk=anamnesis.pk)
            anamnesis.audio = arq_audio
        transcricao = request.POST.get("transcricao", "").strip()
        if transcricao:
            anamnesis.transcricao = transcricao

        if modo_audio:
            if not (transcricao or arq_audio):
                if is_ajax:
                    return JsonResponse(
                        {"ok": False, "erro": "Nenhum áudio ou texto recebido."},
                        status=400,
                    )
                return redirect("anamnesis_wizard", pk=anamnesis.pk)
            anamnesis.save()
            async_task(
                "ia.services.transcrever_e_estruturar_anamnese", anamnesis.pk
            )
            if is_ajax:
                return JsonResponse(
                    {
                        "ok": True,
                        "mensagem": "Áudio enviado para a fila da IA! Atualize em instantes para revisar.",
                    }
                )
            messages.info(
                request,
                "Áudio/transcrição enviados — a IA está processando. "
                "Você pode continuar preenchendo o roteiro.",
            )
            return redirect("anamnesis_wizard", pk=anamnesis.pk)

        payload = dict(anamnesis.payload or {})
        for secao in roteiro_para(anamnesis.tipo):
            for campo in secao["campos"]:
                chave = campo["chave"]
                raw = request.POST.get(f"f_{chave}", "")
                valor = valor_campo(raw, campo["tipo"])
                if valor is None:
                    unset_nested(payload, chave)
                else:
                    set_nested(payload, chave, valor)
        anamnesis.payload = limpar_vazio(payload)
        anamnesis.save()

        enfileirar_ia = bool(transcricao or request.FILES.get("audio"))
        if enfileirar_ia:
            async_task(
                "ia.services.transcrever_e_estruturar_anamnese", anamnesis.pk
            )
            messages.success(
                request,
                "Respostas salvas. A IA está transcrevendo/estruturando — "
                "acompanhe na página da anamnese.",
            )
        else:
            messages.success(request, "Respostas salvas.")
        return redirect("anamnesis_detail", pk=anamnesis.pk)

    return render(
        request,
        "prontuario/anamnesis_wizard.html",
        {
            "anamnesis": anamnesis,
            "patient": anamnesis.patient,
            "secoes": _wizard_context(anamnesis),
            "tri_opcoes": [("", "—"), ("sim", "Sim"), ("nao", "Não"), ("ns", "Não sei")],
            "anamnese_save_url": reverse(
                "anamnesis_transcricao_save", args=[anamnesis.pk]
            ),
        },
    )


@login_required
def anamnesis_detail(request, pk):
    anamnesis = get_object_or_404(Anamnesis.objects.select_related("patient"), pk=pk)
    runs = anamnesis.patient.ai_runs.filter(
        finalidade__in=["transcricao", "resumo_anamnese"]
    ).order_by("-criado_em")[:5]
    return render(
        request,
        "prontuario/anamnesis_detail.html",
        {"anamnesis": anamnesis, "patient": anamnesis.patient, "runs": runs},
    )


@login_required
def anamnesis_transcricao_save(request, pk):
    """Autosave do box 'notas rápidas': grava o texto integral da transcrição."""
    from django.http import JsonResponse

    if request.method != "POST":
        return JsonResponse({"ok": False, "erro": "POST apenas"}, status=405)
    anamnesis = get_object_or_404(Anamnesis, pk=pk)
    try:
        import json as _json

        data = _json.loads(request.body or b"{}")
    except Exception:  # noqa: BLE001
        data = request.POST
    texto = (data.get("texto") or "").strip()
    anamnesis.transcricao = texto
    anamnesis.save(update_fields=["transcricao"])
    return JsonResponse({"ok": True, "chars": len(texto)})


@login_required
def anamnesis_reprocess(request, pk):
    anamnesis = get_object_or_404(Anamnesis, pk=pk)
    async_task("ia.services.transcrever_e_estruturar_anamnese", anamnesis.pk)
    messages.info(request, "Reprocessamento enfileirado.")
    return redirect("anamnesis_detail", pk=pk)


@login_required
def anamnesis_sign(request, pk):
    anamnesis = get_object_or_404(Anamnesis, pk=pk)
    if request.method == "POST":
        anamnesis.status = "assinada"
        anamnesis.assinado_por = request.user
        anamnesis.assinado_em = timezone.now()
        anamnesis.save(update_fields=["status", "assinado_por", "assinado_em", "atualizado_em"])
        messages.success(request, "Anamnese assinada.")
    return redirect("anamnesis_detail", pk=pk)


@login_required
def session_create(request, patient_pk):
    patient = get_object_or_404(Patient, pk=patient_pk)
    form = SessionNoteForm(request.POST or None, patient=patient)
    if request.method == "POST" and form.is_valid():
        note = form.save(commit=False)
        note.patient = patient
        note.save()
        messages.success(request, "Evolução registrada.")
        return redirect("patient_detail", pk=patient.pk)
    return render(
        request,
        "prontuario/session_form.html",
        {"form": form, "patient": patient, "title": "Nova evolução"},
    )


@login_required
def session_edit(request, pk):
    note = get_object_or_404(SessionNote, pk=pk)
    form = SessionNoteForm(request.POST or None, instance=note, patient=note.patient)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Evolução atualizada.")
        return redirect("patient_detail", pk=note.patient.pk)
    return render(
        request,
        "prontuario/session_form.html",
        {"form": form, "patient": note.patient, "title": f"Editar evolução {note.data:%d/%m/%Y}"},
    )


@login_required
def session_sign(request, pk):
    note = get_object_or_404(SessionNote, pk=pk)
    if request.method == "POST":
        note.status = "assinada"
        note.assinado_por = request.user
        note.assinado_em = timezone.now()
        note.save(update_fields=["status", "assinado_por", "assinado_em"])
        messages.success(request, "Evolução assinada.")
    return redirect("patient_detail", pk=note.patient.pk)


@login_required
def plan_generate(request, patient_pk):
    patient = get_object_or_404(Patient, pk=patient_pk)
    if not patient.anamneses.exists():
        messages.error(request, "Cadastre uma anamnese antes de gerar o plano.")
        return redirect("patient_detail", pk=patient.pk)
    async_task("ia.services.gerar_plano_tratamento", patient.pk)
    messages.info(
        request,
        "Plano sendo gerado pela IA — atualize a página em instantes para revisar.",
    )
    return redirect("patient_detail", pk=patient.pk)


@login_required
def plan_detail(request, pk):
    from .contraindicacoes import avaliar_plano

    plano = get_object_or_404(
        TreatmentPlan.objects.select_related("patient", "ai_run"), pk=pk
    )
    alertas_mtc = avaliar_plano(plano)
    tem_critico = any(a["nivel"] == "critico" for a in alertas_mtc)
    return render(
        request,
        "prontuario/plan_detail.html",
        {
            "plano": plano,
            "alertas_mtc": alertas_mtc,
            "tem_critico_mtc": tem_critico,
        },
    )


@login_required
def plan_ajustar(request, pk):
    """Recebe instruções do profissional e enfileira reescrita do plano (v+1)."""
    plano = get_object_or_404(TreatmentPlan, pk=pk)
    if request.method != "POST":
        return redirect("plan_detail", pk=pk)
    instrucoes = (request.POST.get("ajustes") or "").strip()
    if not instrucoes:
        messages.error(request, "Descreva o ajuste desejado antes de enviar.")
        return redirect("plan_detail", pk=pk)
    async_task("ia.services.gerar_ajuste_plano_manual", plano.pk, instrucoes)
    messages.info(
        request,
        "A IA está reescrevendo o plano com seus ajustes — atualize a ficha do paciente em instantes.",
    )
    return redirect("patient_detail", pk=plano.patient.pk)


@login_required
def plan_approve(request, pk):
    from .contraindicacoes import avaliar_plano

    plano = get_object_or_404(TreatmentPlan, pk=pk)
    if request.method == "POST":
        alertas_mtc = avaliar_plano(plano)
        tem_critico = any(a["nivel"] == "critico" for a in alertas_mtc)
        if tem_critico and request.POST.get("confirmar_contraindicacoes") != "1":
            messages.error(
                request,
                "Este plano possui contraindicação crítica MTC. Revise os alertas "
                "e marque a confirmação clínica explícita antes de aprovar.",
            )
            return redirect("plan_detail", pk=pk)
        plano.status = "aprovado"
        plano.aprovado_por = request.user
        plano.aprovado_em = timezone.now()
        plano.save(update_fields=["status", "aprovado_por", "aprovado_em", "atualizado_em"])
        if plano.ai_run:
            plano.ai_run.revisado_por = request.user
            plano.ai_run.revisado_em = timezone.now()
            plano.ai_run.decisao = "aceito"
            plano.ai_run.save(update_fields=["revisado_por", "revisado_em", "decisao"])
        messages.success(request, "Plano aprovado e registrado no prontuário.")
        return redirect("patient_detail", pk=plano.patient.pk)
    return redirect("plan_detail", pk=pk)


@login_required
def session_declaracao_pdf(request, pk):
    """Declaração de comparecimento à sessão em PDF."""
    from django.http import HttpResponse

    from .documentos_pdf import gerar_declaracao_pdf

    note = get_object_or_404(
        SessionNote.objects.select_related("patient", "appointment"), pk=pk
    )
    pdf_bytes = gerar_declaracao_pdf(note)
    resp = HttpResponse(pdf_bytes, content_type="application/pdf")
    resp["Content-Disposition"] = f'inline; filename="declaracao-{note.patient.codigo}-{note.data:%Y%m%d}.pdf"'
    return resp


@login_required
def patient_prontuario_pdf(request, patient_pk):
    """Prontuário completo consolidado do paciente em PDF."""
    from django.http import HttpResponse

    from .documentos_pdf import gerar_prontuario_completo_pdf

    patient = get_object_or_404(Patient, pk=patient_pk)
    pdf_bytes = gerar_prontuario_completo_pdf(patient)
    resp = HttpResponse(pdf_bytes, content_type="application/pdf")
    resp["Content-Disposition"] = f'inline; filename="prontuario-{patient.codigo}.pdf"'
    return resp


@login_required
def transcrever_audio_rapido(request):
    """Transcreve áudio enviado no atendimento (gravação direta ou upload)."""
    if request.method != "POST":
        return JsonResponse({"ok": False, "erro": "Método inválido."}, status=405)
    arq = request.FILES.get("audio")
    if not arq:
        return JsonResponse({"ok": False, "erro": "Nenhum arquivo de áudio recebido."}, status=400)
    if arq.size > 25 * 1024 * 1024:
        return JsonResponse({"ok": False, "erro": "Áudio acima do limite de 25 MB."}, status=400)

    from ia.audio_utils import normalizar_audio
    from ia.providers import AIProviderError, get_transcription_provider

    raw = arq.read()
    if not raw:
        return JsonResponse(
            {
                "ok": False,
                "erro": "Áudio vazio (0 bytes) — verifique se o microfone está liberado e tente gravar novamente.",
            },
            status=400,
        )

    transcriber = get_transcription_provider()
    if transcriber is None:
        return JsonResponse(
            {
                "ok": False,
                "erro": "Nenhum serviço de transcrição configurado — ajuste em Ajustes → Transcrição ou digite o texto manualmente.",
            },
            status=400,
        )
    try:
        ext, content_type = normalizar_audio(raw, arq.name or "", arq.content_type or "")
        texto = transcriber.transcrever_audio(raw, f"audio.{ext}", content_type)
        return JsonResponse({"ok": True, "texto": texto, "formato": ext})
    except AIProviderError as e:
        return JsonResponse({"ok": False, "erro": str(e)}, status=400)
    except Exception as e:
        return JsonResponse({"ok": False, "erro": f"Falha na transcrição: {e}"}, status=500)


@login_required
def protocolo_list(request):
    """Biblioteca pessoal de protocolos / combinações de pontos (MTC)."""
    from .models import Protocolo

    if request.method == "POST":
        acao = request.POST.get("acao", "salvar")
        if acao == "excluir":
            Protocolo.objects.filter(pk=request.POST.get("pk")).delete()
            messages.success(request, "Protocolo removido.")
            return redirect("protocolo_list")
        nome = (request.POST.get("nome") or "").strip()
        pontos = (request.POST.get("pontos") or "").strip()
        if not nome or not pontos:
            messages.error(request, "Informe nome e pontos do protocolo.")
            return redirect("protocolo_list")
        pk = request.POST.get("pk") if acao == "editar" else None
        defaults = {
            "nome": nome,
            "indicacao": (request.POST.get("indicacao") or "").strip(),
            "pontos": pontos,
            "tecnicas": (request.POST.get("tecnicas") or "").strip(),
            "observacoes": (request.POST.get("observacoes") or "").strip(),
            "ativo": request.POST.get("ativo") == "1",
        }
        if pk:
            Protocolo.objects.filter(pk=pk).update(**defaults)
            messages.success(request, "Protocolo atualizado.")
        else:
            Protocolo.objects.create(**defaults)
            messages.success(request, f"Protocolo '{nome}' criado.")
        return redirect("protocolo_list")

    protocolos = Protocolo.objects.all()
    return render(request, "prontuario/protocolos.html", {"protocolos": protocolos})


@login_required
def session_orientacoes_pdf(request, pk):
    """Gera e baixa o PDF de orientações pós-sessão para o paciente."""
    from django.http import HttpResponse

    from .orientacoes_pdf import gerar_orientacoes_pdf

    note = get_object_or_404(SessionNote.objects.select_related("patient"), pk=pk)
    cuidados = request.GET.getlist("c") or None
    texto_livre = (note.payload or {}).get("plano") or ""
    pdf_bytes = gerar_orientacoes_pdf(note, cuidados_keys=cuidados, texto_livre=texto_livre)
    resp = HttpResponse(pdf_bytes, content_type="application/pdf")
    resp["Content-Disposition"] = f'inline; filename="orientacoes-{note.patient.codigo}-{note.data:%Y%m%d}.pdf"'
    return resp


@login_required
def pre_anamnese_gerar(request, patient_pk):
    """Gera link temporário assinado (24h) de pré-anamnese para um paciente."""
    from core.models import Setting
    from .pre_anamnese import gerar_token

    if Setting.get("PRE_ANAMNESE_ATIVA", "0") != "1":
        return JsonResponse(
            {"ok": False, "erro": "Pré-anamnese externa desativada (uso 100% interno)."},
            status=403,
        )
    patient = get_object_or_404(Patient, pk=patient_pk)
    token = gerar_token(patient.pk)
    url = request.build_absolute_uri(reverse("pre_anamnese_form", args=[token]))
    return JsonResponse({"ok": True, "url": url, "expira_em": "24 horas"})


def pre_anamnese_form(request, token):
    """Formulário de pré-anamnese via link temporário assinado (desativado por padrão)."""
    from django.http import Http404

    from core.models import Setting
    from pacientes.models import Consent
    from .pre_anamnese import validar_token

    if Setting.get("PRE_ANAMNESE_ATIVA", "0") != "1":
        raise Http404("Pré-anamnese externa desativada.")

    pid, motivo = validar_token(token)
    if not pid:
        return render(
            request,
            "prontuario/pre_anamnese.html",
            {"erro": "expirado" if motivo == "expirado" else "invalido"},
            status=403,
        )
    patient = get_object_or_404(Patient, pk=pid)

    if request.method == "POST":
        if request.POST.get("aceite_lgpd") != "1":
            return render(
                request,
                "prontuario/pre_anamnese.html",
                {"patient": patient, "erro_form": "É necessário aceitar o termo de consentimento LGPD."},
            )
        queixa = request.POST.get("queixa_principal", "").strip()
        historico = request.POST.get("historico", "").strip()
        eva_raw = request.POST.get("eva_dor", "").strip()
        eva = int(eva_raw) if eva_raw.isdigit() and 0 <= int(eva_raw) <= 10 else None
        gestante = request.POST.get("gestante", "")
        anticoag = request.POST.get("usa_anticoagulante") == "1"
        marcapasso = request.POST.get("tem_marcapasso") == "1"
        alertas = request.POST.get("alertas_saude", "").strip()

        # Atualiza checklist de segurança
        if gestante in ("", "nao", "sim", "nao_sei"):
            patient.gestante = gestante
        patient.usa_anticoagulante = anticoag
        patient.tem_marcapasso = marcapasso
        if alertas:
            atual = (patient.alertas_saude or "").strip()
            patient.alertas_saude = f"{atual}\n{alertas}".strip() if atual else alertas
        patient.save()

        # Registra consentimento LGPD com timestamp e IP
        ip = (request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip()
              or request.META.get("REMOTE_ADDR") or None)
        Consent.objects.create(
            patient=patient,
            tipo="lgpd_saude",
            versao_texto="pre-anamnese-v1",
            ip=ip,
            user_agent=(request.META.get("HTTP_USER_AGENT") or "")[:300],
        )

        # Cria rascunho de anamnese inicial
        ultima = patient.anamneses.order_by("-versao").first()
        Anamnesis.objects.create(
            patient=patient,
            tipo="inicial",
            versao=(ultima.versao + 1) if ultima else 1,
            status="rascunho",
            payload={
                "origem": "pre_anamnese_link_24h",
                "queixa_principal": queixa,
                "historico": historico,
                "eva_dor": eva,
                "seguranca": {
                    "gestante": gestante,
                    "usa_anticoagulante": anticoag,
                    "tem_marcapasso": marcapasso,
                    "alertas_saude": alertas,
                },
            },
        )
        return render(
            request,
            "prontuario/pre_anamnese.html",
            {"patient": patient, "concluido": True},
        )

    return render(request, "prontuario/pre_anamnese.html", {"patient": patient})


DECISOES_ATENDIMENTO = {
    "seguir": "Seguiu o plano proposto",
    "ajustar": "Seguiu com ajustes",
    "improvisar": "Improvisou (fora do plano)",
}


@login_required
def atendimento_iniciar(request):
    """Tela de início de atendimento: escolhe paciente (agenda, qualquer um
    ou cadastra novo) e abre a sessão de atendimento."""
    atendimento_tasks.encerrar_inativos()

    abertos = list(atendimento_tasks.atendimentos_abertos())
    agora = timezone.now()
    proximos = (
        Appointment.objects.filter(
            status__in=Appointment.STATUS_ATIVOS,
            is_bloqueio=False,
            fim__gte=agora - datetime.timedelta(hours=2),
        )
        .select_related("patient")
        .order_by("inicio")[:20]
    )
    pacientes = Patient.objects.filter(ativo=True).order_by("nome")
    pre_patient = request.GET.get("patient", "")
    conflito = None

    if request.method == "POST":
        patient = get_object_or_404(Patient, pk=request.POST.get("patient"))
        outros = [
            a for a in atendimento_tasks.atendimentos_abertos()
            if a.patient_id != patient.pk
        ]
        fechar_pk = request.POST.get("fechar_aberto")
        manter = request.POST.get("manter_abertos") == "1"
        if outros and not fechar_pk and not manter:
            conflito = outros[0]
            pre_patient = str(patient.pk)
        else:
            if fechar_pk:
                alvo = get_object_or_404(
                    AtendimentoAberto, pk=fechar_pk, status="aberto"
                )
                atendimento_tasks.encerrar(alvo, como="manual")
            appt = None
            appt_id = request.POST.get("appointment")
            if appt_id:
                appt = Appointment.objects.filter(pk=appt_id).first()
            sessao = atendimento_tasks.abrir_atendimento(patient, appt)
            messages.success(
                request,
                f"Atendimento iniciado — sessão {sessao.numero_sessao} de {patient.nome}.",
            )
            return redirect("atendimento", patient_pk=patient.pk)

    return render(
        request,
        "prontuario/atendimento_iniciar.html",
        {
            "abertos": abertos,
            "proximos": proximos,
            "pacientes": pacientes,
            "pre_patient": pre_patient,
            "conflito": conflito,
        },
    )


@login_required
def atendimento_ping(request, pk):
    """Heartbeat da tela de atendimento — evita o encerramento automático."""
    sessao = get_object_or_404(AtendimentoAberto, pk=pk, status="aberto")
    sessao.ultimo_acesso_em = timezone.now()
    sessao.save(update_fields=["ultimo_acesso_em"])
    return JsonResponse({"ok": True})


@login_required
def atendimento_encerrar(request, pk):
    """Encerra um atendimento aberto sem gerar SessionNote."""
    sessao = get_object_or_404(AtendimentoAberto, pk=pk, status="aberto")
    atendimento_tasks.encerrar(sessao, como="manual")
    messages.success(
        request,
        f"Atendimento de {sessao.patient.nome} encerrado sem registro.",
    )
    return redirect("patient_detail", pk=sessao.patient.pk)


@login_required
def atendimento(request, patient_pk):
    """Tela de atendimento: paciente chegou, profissional vê a sugestão da IA,
    decide seguir/desviar (com justificativa) e registra o tratamento realizado."""
    patient = get_object_or_404(Patient, pk=patient_pk)

    atendimento_tasks.encerrar_inativos()
    sessao_aberta = atendimento_tasks.atendimento_aberto_de(patient)
    outro_aberto = None

    agora = timezone.now()
    # agendamento: o da sessão aberta tem prioridade; senão, o mais relevante
    if sessao_aberta and sessao_aberta.appointment_id:
        appt = sessao_aberta.appointment
    else:
        appt = (
            Appointment.objects.filter(
                patient=patient,
                status__in=["em_atendimento", "confirmado", "agendado"],
                fim__gte=agora - datetime.timedelta(hours=3),
            )
            .order_by("inicio")
            .first()
        )

    # abrir sessão automaticamente se não houver nenhuma em aberto;
    # se outro paciente já tem atendimento aberto, apenas avisa
    if not sessao_aberta:
        existente = atendimento_tasks.atendimento_aberto_de()
        if existente is None:
            sessao_aberta = atendimento_tasks.abrir_atendimento(patient, appt)
            messages.info(
                request,
                f"Atendimento iniciado — sessão {sessao_aberta.numero_sessao}. "
                "Ele será encerrado após 2h sem atividade ou ao salvar.",
            )
        else:
            outro_aberto = existente
    else:
        sessao_aberta.ultimo_acesso_em = timezone.now()
        sessao_aberta.save(update_fields=["ultimo_acesso_em"])

    plano_aprovado = patient.planos.filter(status="aprovado").order_by("-versao").first()
    plano_ultimo = patient.planos.order_by("-versao").first()
    plano_base = plano_aprovado or plano_ultimo

    if request.method == "POST":
        decisao = request.POST.get("decisao", "")
        justificativa = request.POST.get("justificativa_desvio", "").strip()
        if decisao not in DECISOES_ATENDIMENTO:
            messages.error(request, "Selecione como o tratamento foi conduzido.")
        elif decisao != "seguir" and not justificativa:
            messages.error(
                request,
                "Informe a justificativa do desvio em relação ao plano proposto.",
            )
        else:
            pontos = [
                p.strip()
                for p in request.POST.get("pontos", "").split(",")
                if p.strip()
            ]
            tecnicas = [
                p.strip()
                for p in request.POST.get("tecnicas", "").split(",")
                if p.strip()
            ]
            # insumos utilizados: checkboxes insumo_{pk} + qtd insumo_qtd_{pk}
            insumos = []
            from decimal import Decimal, InvalidOperation
            from estoque.models import Movimentacao

            for m in Material.objects.filter(ativo=True, mostrar_atendimento=True):
                if request.POST.get(f"insumo_{m.pk}"):
                    raw_q = request.POST.get(f"insumo_qtd_{m.pk}", "")
                    try:
                        usos = int(Decimal(str(raw_q).replace(",", ".")))
                    except (InvalidOperation, ValueError):
                        usos = 0
                    if usos <= 0:
                        continue
                    # consumo real no estoque = usos × qtd_por_uso (ex.: 3 g por uso de algodão)
                    consumo = usos * m.qtd_por_uso
                    insumos.append({
                        "material": m.pk,
                        "nome": m.nome,
                        "qtd": str(usos),
                        "unidade": "usos",
                        "consumo_estoque": str(consumo),
                        "unidade_estoque": m.get_unidade_display(),
                    })
            insumos_outros = [
                p.strip()
                for p in request.POST.get("insumos_outros", "").split(",")
                if p.strip()
            ]
            if insumos_outros:
                insumos.append({"nome": "Outros: " + ", ".join(insumos_outros),
                                "qtd": "", "unidade": ""})
            eva_raw = request.POST.get("eva_dor", "").strip()
            eva = None
            if eva_raw:
                try:
                    eva = max(0, min(10, int(eva_raw)))
                except ValueError:
                    eva = None
            mtc = {
                "lingua_corpo": [x.strip() for x in request.POST.getlist("mtc_lingua_corpo") if x.strip()],
                "lingua_saburra": [x.strip() for x in request.POST.getlist("mtc_lingua_saburra") if x.strip()],
                "pulso": [x.strip() for x in request.POST.getlist("mtc_pulso") if x.strip()],
            }
            payload = {
                "subjetivo": request.POST.get("subjetivo", "").strip(),
                "objetivo": request.POST.get("objetivo", "").strip(),
                "avaliacao": request.POST.get("avaliacao", "").strip(),
                "plano": request.POST.get("plano_sessao", "").strip(),
                "pontos": pontos,
                "tecnicas": tecnicas,
                "insumos": insumos,
                "decisao": decisao,
                "mtc": mtc,
            }
            # dados financeiros (modal "Finalizar atendimento")
            finalizar = request.POST.get("finalizar") == "1"
            cobr_tipo = request.POST.get("cobr_tipo", "pendente")
            pacote_cobr = None
            if finalizar and cobr_tipo == "pacote":
                pk_cobr = request.POST.get("cobr_pacote", "")
                pacote_cobr = SessionPackage.objects.filter(
                    pk=pk_cobr, patient=patient, status="ativo"
                ).first()
                if not pacote_cobr:
                    cobr_tipo = "pendente"
            cobr = None
            if finalizar and cobr_tipo != "pendente":
                from decimal import Decimal as _D
                valor_raw = request.POST.get("cobr_valor", "").strip().replace(",", ".")
                try:
                    valor_cobr = _D(valor_raw) if valor_raw else None
                except Exception:
                    valor_cobr = None
                # avulsa/convênio exigem valor para gerar lançamento
                if cobr_tipo in ("avulsa", "convenio") and not valor_cobr:
                    cobr_tipo = "pendente"
                else:
                    cobr = {
                        "tipo": cobr_tipo,
                        "metodo": request.POST.get("cobr_metodo", "pix"),
                        "valor": valor_cobr,
                        "status": request.POST.get("cobr_status", "efetivado"),
                        "convenio": request.POST.get("cobr_convenio", "").strip(),
                        "data": request.POST.get("cobr_data") or None,
                    }
                    if cobr_tipo == "pacote":
                        cobr["pacote"] = pacote_cobr.pk if pacote_cobr else None
            if pacote_cobr:
                payload["pacote_usado"] = pacote_cobr.pk

            note = SessionNote.objects.create(
                patient=patient,
                appointment=appt,
                data=(appt.inicio.date() if appt else timezone.localdate()),
                payload=payload,
                eva_dor=eva,
                plano_base=plano_base,
                seguiu_plano=(decisao == "seguir"),
                justificativa_desvio=justificativa,
                cobranca_pendente=not (cobr and cobr["tipo"] != "pendente"),
            )

            # baixa do agendamento + dados financeiros (se finalizado)
            if appt and appt.status != "concluido":
                appt.status = "concluido"
                appt.save(update_fields=["status", "atualizado_em"])
            if cobr and cobr["tipo"] != "pendente":
                from financeiro.cobrancas import lancar_cobranca_sessao
                lancar_cobranca_sessao(note, patient, appt, cobr, pacote_cobr)

            # baixa de estoque dos insumos marcados (usos × qtd_por_uso)
            for ins in insumos:
                if ins.get("material") and ins.get("consumo_estoque"):
                    try:
                        q = Decimal(ins["consumo_estoque"])
                    except Exception:
                        continue
                    if q > 0:
                        Movimentacao.objects.create(
                            material_id=ins["material"],
                            tipo="saida",
                            quantidade=q,
                            motivo=f"Sessão {note.data:%d/%m/%Y} — {patient.nome} ({ins['qtd']} usos)",
                            data=note.data,
                        )

            async_task("ia.services.gerar_ajuste_pos_sessao", note.pk)

            # encerra a sessão de atendimento aberta vinculando a evolução
            if sessao_aberta:
                atendimento_tasks.encerrar(
                    sessao_aberta, como="salvo", session_note=note
                )

            messages.success(
                request,
                "Atendimento registrado e sessão encerrada. A IA vai propor "
                "um ajuste do plano — revise na ficha do paciente.",
            )
            return redirect("patient_detail", pk=patient.pk)

    pontos_sugeridos = []
    if plano_base and plano_base.pontos_sugeridos:
        pontos_sugeridos = [
            p.get("ponto", "") if isinstance(p, dict) else str(p)
            for p in plano_base.pontos_sugeridos
        ]

    # insumos agrupados por categoria, só os marcados para aparecer no atendimento
    insumos_grupos = []
    atual_cat = None
    for m in Material.objects.filter(ativo=True, mostrar_atendimento=True).order_by("categoria", "nome"):
        cat_label = m.get_categoria_display()
        if cat_label != atual_cat:
            insumos_grupos.append({"categoria": cat_label, "materiais": []})
            atual_cat = cat_label
        # usos são sempre inteiros; str() evita o "12,00" localizado
        usos_padrao = int(m.uso_por_sessao) if m.uso_por_sessao else 0
        m.qtd_padrao = str(usos_padrao) if usos_padrao > 0 else "1"
        insumos_grupos[-1]["materiais"].append(m)

    from .models import Protocolo

    ultimas_sessoes = list(patient.sessoes.order_by("-data", "-criado_em")[:3])
    ultima_sessao = ultimas_sessoes[0] if ultimas_sessoes else None
    ultimos_pontos = ", ".join((ultima_sessao.payload or {}).get("pontos", [])) if ultima_sessao else ""
    ultimas_tecnicas = ", ".join((ultima_sessao.payload or {}).get("tecnicas", [])) if ultima_sessao else ""

    return render(
        request,
        "prontuario/atendimento.html",
        {
            "patient": patient,
            "appointment": appt,
            "plano": plano_base,
            "plano_aprovado": plano_aprovado,
            "decisoes": DECISOES_ATENDIMENTO,
            "pontos_sugeridos": pontos_sugeridos,
            "sessao_aberta": sessao_aberta,
            "outro_aberto": outro_aberto,
            "insumos_grupos": insumos_grupos,
            "protocolos_ativos": list(Protocolo.objects.filter(ativo=True)),
            "ultimas_sessoes": ultimas_sessoes,
            "ultimos_pontos": ultimos_pontos,
            "ultimas_tecnicas": ultimas_tecnicas,
            "mtc_lingua_corpo": ["Pálida", "Rosada", "Vermelha", "Bordas/ponta vermelhas", "Púrpura", "Edemaciada", "Marcas dentárias", "Fissurada"],
            "mtc_lingua_saburra": ["Fina branca", "Espessa branca", "Amarela fina", "Amarela espessa", "Pegajosa/gordurosa", "Ausente/descascada"],
            "mtc_pulso": ["Corda (tenso)", "Escorregadio", "Fino", "Fraco/vazio", "Profundo", "Superficial", "Rápido", "Lento", "Irregular"],
            "pacotes_disponiveis": list(
                patient.pacotes.filter(status="ativo").order_by("-criado_em")
            ),
            "pacote_appt_id": appt.pacote_id if appt else None,
            "cobr_tipos": [
                ("avulsa", "💵 Sessão avulsa — cliente paga direto"),
                ("pacote", "📦 Usou plano/pacote contratado"),
                ("convenio", "🏥 Convênio / plano de saúde"),
                ("cortesia", "🎁 Cortesia — não cobrar"),
                ("pendente", "⏳ Deixar pendente (completar depois)"),
            ],
            "metodos": Transaction.METODO_CHOICES,
            "valor_sessao": (
                str(appt.valor).replace(".", ",") if appt and appt.valor else ""
            ),
            "numero_sessao": (
                sessao_aberta.numero_sessao if sessao_aberta
                else patient.sessoes.count() + 1
            ),
            "draft_key": f"nr_atend_{patient.pk}_{appt.pk if appt else 'sem'}",
        },
    )

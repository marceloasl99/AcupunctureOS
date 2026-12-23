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
    """Biblioteca em 3 abas separadas: Sistêmica (Agulhas & Moxa), Auriculoterapia e Meus."""
    import json as _json

    from .models import Protocolo
    from .pontos_mtc import catalogo_para_js
    from .protocolos_mtc import (
        PROTOCOLOS_AURICULARES_MTC,
        PROTOCOLOS_CLASSICOS_MTC,
        PROTOCOLOS_SISTEMICOS_MTC,
        _tem_cautela_gestacao,
        buscar_protocolo_classico,
        categorias_sistemicas_resumo,
        classificar_protocolo,
        pontos_do_protocolo,
    )

    if request.method == "POST":
        acao = request.POST.get("acao", "salvar")
        if acao == "excluir":
            Protocolo.objects.filter(pk=request.POST.get("pk")).delete()
            messages.success(request, "Protocolo removido.")
            return redirect(f"{reverse('protocolo_list')}?aba=meus")
        if acao == "alternar_ativo":
            obj = Protocolo.objects.filter(pk=request.POST.get("pk")).first()
            if obj:
                obj.ativo = not obj.ativo
                obj.save(update_fields=["ativo"])
                estado = "ativado" if obj.ativo else "desativado"
                messages.success(request, f"Protocolo '{obj.nome}' {estado}.")
            return redirect(f"{reverse('protocolo_list')}?aba=meus")
        if acao == "clonar_padrao":
            orig = buscar_protocolo_classico(request.POST.get("classico_id", ""))
            if not orig:
                messages.error(request, "Protocolo clássico não encontrado.")
                return redirect(f"{reverse('protocolo_list')}?aba=sistemicos")
            nome = orig["nome"]
            if Protocolo.objects.filter(nome=nome).exists():
                nome = f"{nome} (cópia)"
            Protocolo.objects.create(
                nome=nome,
                indicacao=f"{orig['indicacao']} · Padrão: {orig['padrao_mtc']}"[:200],
                pontos=orig["pontos"],
                tecnicas=orig["tecnicas"][:200],
                observacoes=orig["observacoes"],
                ativo=True,
            )
            messages.success(request, f"Protocolo '{nome}' copiado para Meus Protocolos — você já pode editá-lo!")
            return redirect(f"{reverse('protocolo_list')}?aba=meus")
        nome = (request.POST.get("nome") or "").strip()
        pontos = (request.POST.get("pontos") or "").strip()
        if not nome or not pontos:
            messages.error(request, "Informe nome e pontos do protocolo.")
            return redirect(f"{reverse('protocolo_list')}?aba=meus")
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
        return redirect(f"{reverse('protocolo_list')}?aba=meus")

    protocolos = []
    for pr in Protocolo.objects.all().order_by("-ativo", "nome"):
        info = classificar_protocolo(pr.pontos, pr.tecnicas)
        pr.pontos_chips = pontos_do_protocolo(pr.pontos)
        pr.cautela_gestacao = _tem_cautela_gestacao(pr.pontos)
        pr.tipo = info["tipo"]
        pr.usa_moxa = info["usa_moxa"]
        pr.somente_moxa = info["somente_moxa"]
        pr.usa_ventosa = info["usa_ventosa"]
        pr.usa_agulha = info["usa_agulha"]
        pr.modalidade_label = info["modalidade_label"]
        protocolos.append(pr)

    q_inicial = (request.GET.get("q") or "").strip()
    aba_req = (request.GET.get("aba") or "").strip().lower()
    if aba_req in ("sistemicos", "auriculo", "meus"):
        aba_ativa = aba_req
    elif aba_req == "classicos":
        aba_ativa = "auriculo" if "aur-" in q_inicial.lower() else "sistemicos"
    else:
        aba_ativa = "meus" if protocolos else "sistemicos"

    atlas_js = catalogo_para_js()
    cods_validos = {p["codigo"] for p in atlas_js}

    return render(
        request,
        "prontuario/protocolos.html",
        {
            "protocolos": protocolos,
            "protocolos_classicos": PROTOCOLOS_CLASSICOS_MTC,
            "protocolos_sistemicos": PROTOCOLOS_SISTEMICOS_MTC,
            "protocolos_auriculares": PROTOCOLOS_AURICULARES_MTC,
            "categorias_sistemicas_resumo": categorias_sistemicas_resumo(),
            "qtd_so_agulha": sum(1 for p in PROTOCOLOS_SISTEMICOS_MTC if p["usa_agulha"] and not p["usa_moxa"] and not p["usa_ventosa"]),
            "qtd_moxa": sum(1 for p in PROTOCOLOS_SISTEMICOS_MTC if p["usa_moxa"]),
            "qtd_so_moxa": sum(1 for p in PROTOCOLOS_SISTEMICOS_MTC if p["somente_moxa"]),
            "qtd_ventosa": sum(1 for p in PROTOCOLOS_SISTEMICOS_MTC if p["usa_ventosa"]),
            "meus_qtd_sist": sum(1 for p in protocolos if p.tipo == "sistemico"),
            "meus_qtd_aur": sum(1 for p in protocolos if p.tipo == "auriculo"),
            "meus_qtd_moxa": sum(1 for p in protocolos if p.usa_moxa),
            "aba_ativa": aba_ativa,
            "q_inicial": q_inicial,
            "atlas_pontos_json": _json.dumps(atlas_js, ensure_ascii=False),
            "cods_atlas_validos": cods_validos,
        },
    )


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


def _sanitizar_itens_pontos(raw_itens):
    """Sanitiza lista de pontos vinda do frontend para persistir no prontuário."""
    out = []
    if not isinstance(raw_itens, list):
        return out
    vistas_ok = ("anterior", "posterior", "auricular")
    lats_ok = ("", "bilateral", "E", "D")
    for idx, it in enumerate(raw_itens[:80]):
        if not isinstance(it, dict):
            continue
        vista = it.get("vista", "anterior")
        if vista not in vistas_ok:
            vista = "anterior"
        max_x, max_y = (220, 280) if vista == "auricular" else (240, 470)
        try:
            x = max(8.0, min(float(max_x - 8), float(it.get("x", max_x / 2))))
            y = max(8.0, min(float(max_y - 8), float(it.get("y", max_y / 2))))
        except (TypeError, ValueError):
            x, y = (110.0, 140.0) if vista == "auricular" else (120.0, 155.0)
        lat = str(it.get("lat") or "").strip()
        if lat not in lats_ok:
            lat = ""
        label = str(it.get("label") or it.get("codigo") or "").strip()[:120]
        if not label:
            continue
        codigo = str(it.get("codigo") or label).strip()[:40]
        short = str(it.get("short") or codigo)[:14].strip()
        out.append({
            "id": str(it.get("id") or f"pt_{idx}")[:60],
            "codigo": codigo,
            "short": short,
            "label": label,
            "vista": vista,
            "x": round(x, 1),
            "y": round(y, 1),
            "bilateral": bool(it.get("bilateral", False)),
            "lat": lat,
            "funcao": str(it.get("funcao") or "").strip()[:300],
            "tecnica": str(it.get("tecnica") or "").strip()[:120],
            "origem": str(it.get("origem") or "manual").strip()[:20],
            "aplicado": bool(it.get("aplicado", True)),
            "cautela_gestacao": bool(it.get("cautela_gestacao", False)),
            "mapeado": bool(it.get("mapeado", True)),
        })
    return out


@login_required
def atendimento_pontos_salvar(request, patient_pk):
    """Salva ou confirma pontos aplicados (AJAX) sem encerrar a tela de atendimento."""
    import json as _json

    from .pontos_mtc import formatar_pontos_texto

    if request.method != "POST":
        return JsonResponse({"ok": False, "erro": "Use POST."}, status=405)

    patient = get_object_or_404(Patient, pk=patient_pk)
    try:
        body = _json.loads(request.body or b"{}")
    except ValueError:
        return JsonResponse({"ok": False, "erro": "JSON inválido."}, status=400)

    acao = body.get("acao", "salvar")
    if acao not in ("salvar", "confirmar"):
        return JsonResponse({"ok": False, "erro": "Ação inválida."}, status=400)

    itens = _sanitizar_itens_pontos(body.get("itens", []))
    agora_local = timezone.localtime(timezone.now())
    hhmm = agora_local.strftime("%H:%M")

    sessao_aberta = atendimento_tasks.atendimento_aberto_de(patient)
    anterior = (
        sessao_aberta.pontos_rascunho
        if sessao_aberta and isinstance(sessao_aberta.pontos_rascunho, dict)
        else request.session.get(f"atend_pontos_{patient.pk}", {})
    )
    confirmado = (acao == "confirmar")
    confirmado_em = hhmm if confirmado else (anterior.get("confirmado_em", "") if acao == "salvar" and anterior.get("confirmado") else "")
    if acao == "salvar" and anterior.get("confirmado"):
        # editar/salvar após confirmar marca como atualizado aguardando nova confirmação
        confirmado = False
        confirmado_em = ""

    estado = {
        "itens": itens,
        "confirmado": confirmado,
        "salvo_em": hhmm,
        "confirmado_em": confirmado_em,
    }

    if sessao_aberta:
        sessao_aberta.pontos_rascunho = estado
        sessao_aberta.ultimo_acesso_em = timezone.now()
        sessao_aberta.save(update_fields=["pontos_rascunho", "ultimo_acesso_em"])
    else:
        request.session[f"atend_pontos_{patient.pk}"] = estado
        request.session.modified = True

    total_aplicados = sum(1 for it in itens if it.get("aplicado", True))
    return JsonResponse({
        "ok": True,
        "acao": acao,
        "confirmado": confirmado,
        "salvo_em": hhmm,
        "confirmado_em": confirmado_em,
        "total_aplicados": total_aplicados,
        "pontos_texto": formatar_pontos_texto(itens),
    })


def _fmt_consumo_insumo(material):
    """Formata o consumo unitário de forma curta e legível p/ tabela de insumos."""
    qtd = material.qtd_por_uso or 0
    if qtd == 0:
        return "reutilizável"
    un_map = {
        "unidades": "un.",
        "gramas": "g",
        "ml": "ml",
        "m": "m",
        "cm": "cm",
        "cx": "cx",
        "pacote": "pct",
        "frasco": "fr.",
        "par": "par",
    }
    un_raw = (material.get_unidade_display() or "").strip()
    un_curta = un_map.get(un_raw.lower(), un_raw)
    if qtd == int(qtd):
        qtd_txt = str(int(qtd))
    else:
        qtd_txt = f"{qtd:g}".replace(".", ",")
    return f"{qtd_txt} {un_curta}/uso"


def _cat_curta_insumo(cat_label):
    """Encurta rótulo de categoria p/ caber alinhado no badge da tabela."""
    txt = (cat_label or "").split("(")[0].split("/")[0].strip()
    return txt or "Geral"


@login_required
def atendimento_rascunho_salvar(request, patient_pk):
    """Salva TODO o rascunho do atendimento (AJAX) sem encerrar e sem baixar estoque."""
    import json as _json

    if request.method != "POST":
        return JsonResponse({"ok": False, "erro": "Use POST."}, status=405)

    patient = get_object_or_404(Patient, pk=patient_pk)
    try:
        body = _json.loads(request.body or b"{}")
    except ValueError:
        return JsonResponse({"ok": False, "erro": "JSON inválido."}, status=400)

    decisao = str(body.get("decisao") or "seguir")
    if decisao not in DECISOES_ATENDIMENTO:
        decisao = "seguir"

    eva_raw = str(body.get("eva_dor") if body.get("eva_dor") is not None else "").strip()
    eva_val = ""
    if eva_raw:
        try:
            eva_val = str(max(0, min(10, int(eva_raw))))
        except ValueError:
            eva_val = ""

    insumos_clean = {}
    raw_ins = body.get("insumos")
    if isinstance(raw_ins, dict):
        for k, v in list(raw_ins.items())[:100]:
            ks = str(k).strip()
            if not ks.isdigit() or not isinstance(v, dict):
                continue
            try:
                qtd = max(0, int(float(str(v.get("qtd", 0)).replace(",", "."))))
            except (TypeError, ValueError):
                qtd = 0
            marcado = bool(v.get("marcado", False))
            insumos_clean[ks] = {"marcado": marcado, "qtd": qtd}

    def _str_list(val):
        if not isinstance(val, list):
            return []
        return [str(x).strip()[:80] for x in val[:30] if str(x).strip()]

    agora_local = timezone.localtime(timezone.now())
    hhmm = agora_local.strftime("%H:%M")

    rascunho = {
        "decisao": decisao,
        "justificativa_desvio": str(body.get("justificativa_desvio") or "").strip()[:4000],
        "mtc_lingua_corpo": _str_list(body.get("mtc_lingua_corpo")),
        "mtc_lingua_saburra": _str_list(body.get("mtc_lingua_saburra")),
        "mtc_pulso": _str_list(body.get("mtc_pulso")),
        "subjetivo": str(body.get("subjetivo") or "").strip()[:8000],
        "objetivo": str(body.get("objetivo") or "").strip()[:8000],
        "avaliacao": str(body.get("avaliacao") or "").strip()[:4000],
        "plano_sessao": str(body.get("plano_sessao") or "").strip()[:4000],
        "tecnicas": str(body.get("tecnicas") or "").strip()[:500],
        "eva_dor": eva_val,
        "insumos": insumos_clean,
        "insumos_outros": str(body.get("insumos_outros") or "").strip()[:500],
        "salvo_em": hhmm,
    }

    pontos_itens = None
    if "pontos_itens" in body and isinstance(body.get("pontos_itens"), list):
        pontos_itens = _sanitizar_itens_pontos(body.get("pontos_itens"))

    sessao_aberta = atendimento_tasks.atendimento_aberto_de(patient)
    if sessao_aberta:
        sessao_aberta.rascunho = rascunho
        update_fields = ["rascunho", "ultimo_acesso_em"]
        if pontos_itens is not None:
            ant = sessao_aberta.pontos_rascunho if isinstance(sessao_aberta.pontos_rascunho, dict) else {}
            mesmo = ant.get("itens") == pontos_itens
            sessao_aberta.pontos_rascunho = {
                "itens": pontos_itens,
                "confirmado": bool(ant.get("confirmado", False)) if mesmo else False,
                "salvo_em": hhmm,
                "confirmado_em": str(ant.get("confirmado_em") or "") if mesmo else "",
            }
            update_fields.append("pontos_rascunho")
        sessao_aberta.ultimo_acesso_em = timezone.now()
        sessao_aberta.save(update_fields=update_fields)
    else:
        request.session[f"atend_rascunho_{patient.pk}"] = rascunho
        if pontos_itens is not None:
            ant = request.session.get(f"atend_pontos_{patient.pk}", {})
            mesmo = ant.get("itens") == pontos_itens
            request.session[f"atend_pontos_{patient.pk}"] = {
                "itens": pontos_itens,
                "confirmado": bool(ant.get("confirmado", False)) if mesmo else False,
                "salvo_em": hhmm,
                "confirmado_em": str(ant.get("confirmado_em") or "") if mesmo else "",
            }
        request.session.modified = True

    total_insumos = sum(1 for v in insumos_clean.values() if v.get("marcado"))
    total_pontos = (
        sum(1 for it in pontos_itens if it.get("aplicado", True))
        if pontos_itens is not None
        else 0
    )
    return JsonResponse({
        "ok": True,
        "salvo_em": hhmm,
        "total_pontos": total_pontos,
        "total_insumos": total_insumos,
    })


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
            import json as _json

            pontos_mapa = []
            raw_mapa = request.POST.get("pontos_mapa_json", "").strip()
            if raw_mapa:
                try:
                    pontos_mapa = _sanitizar_itens_pontos(_json.loads(raw_mapa))
                except ValueError:
                    pontos_mapa = []
            payload = {
                "subjetivo": request.POST.get("subjetivo", "").strip(),
                "objetivo": request.POST.get("objetivo", "").strip(),
                "avaliacao": request.POST.get("avaliacao", "").strip(),
                "plano": request.POST.get("plano_sessao", "").strip(),
                "pontos": pontos,
                "pontos_mapa": pontos_mapa,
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
            request.session.pop(f"atend_pontos_{patient.pk}", None)
            request.session.pop(f"atend_rascunho_{patient.pk}", None)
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

    import json as _json

    from .pontos_mtc import catalogo_para_js, formatar_pontos_texto, resolver_pontos_plano

    pontos_plano_ia = resolver_pontos_plano(
        plano_base.pontos_sugeridos if plano_base else []
    )
    salvo = (
        sessao_aberta.pontos_rascunho
        if sessao_aberta and isinstance(sessao_aberta.pontos_rascunho, dict)
        else request.session.get(f"atend_pontos_{patient.pk}", {})
    )
    if salvo and isinstance(salvo.get("itens"), list):
        estado_inicial = {
            "itens": _sanitizar_itens_pontos(salvo.get("itens")),
            "confirmado": bool(salvo.get("confirmado", False)),
            "salvo_em": str(salvo.get("salvo_em") or ""),
            "confirmado_em": str(salvo.get("confirmado_em") or ""),
        }
    else:
        estado_inicial = {
            "itens": pontos_plano_ia,
            "confirmado": False,
            "salvo_em": "",
            "confirmado_em": "",
        }
    pontos_sugeridos = [
        p.get("ponto", "") if isinstance(p, dict) else str(p)
        for p in (plano_base.pontos_sugeridos if plano_base else [])
    ]
    pontos_texto_inicial = formatar_pontos_texto(estado_inicial["itens"])

    rascunho = (
        sessao_aberta.rascunho
        if sessao_aberta and isinstance(sessao_aberta.rascunho, dict)
        else request.session.get(f"atend_rascunho_{patient.pk}", {})
    ) or {}
    rasc_insumos = rascunho.get("insumos") if isinstance(rascunho.get("insumos"), dict) else {}

    # insumos em lista única compacta ordenada por categoria e nome
    insumos_lista = []
    for m in Material.objects.filter(ativo=True, mostrar_atendimento=True).order_by("categoria", "nome"):
        cat_label = m.get_categoria_display()
        usos_padrao = int(m.uso_por_sessao) if m.uso_por_sessao else 0
        m.qtd_padrao = str(usos_padrao) if usos_padrao > 0 else "1"
        m.cat_curta = _cat_curta_insumo(cat_label)
        m.consumo_fmt = _fmt_consumo_insumo(m)
        m.e_padrao = bool(usos_padrao > 0 and (m.qtd_por_uso or 0) > 0)
        salvo_m = rasc_insumos.get(str(m.pk)) if isinstance(rasc_insumos.get(str(m.pk)), dict) else None
        m.marcado = bool(salvo_m.get("marcado", False)) if salvo_m else False
        if salvo_m and salvo_m.get("qtd") is not None:
            m.qtd_salva = str(salvo_m.get("qtd"))
        else:
            m.qtd_salva = m.qtd_padrao
        insumos_lista.append(m)

    from .models import Protocolo
    from .protocolos_mtc import (
        classificar_protocolo,
        protocolos_auriculares,
        protocolos_sistemicos_agrupados,
    )

    custom_sist = []
    custom_aur = []
    custom_misto = []
    for pr in Protocolo.objects.filter(ativo=True).order_by("nome"):
        info = classificar_protocolo(pr.pontos, pr.tecnicas)
        pr.tipo = info["tipo"]
        pr.usa_moxa = info["usa_moxa"]
        pr.modalidade_label = info["modalidade_label"]
        if pr.tipo == "auriculo":
            custom_aur.append(pr)
        elif pr.tipo == "misto":
            custom_misto.append(pr)
        else:
            custom_sist.append(pr)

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
            "pontos_texto_inicial": pontos_texto_inicial,
            "atlas_pontos_json": _json.dumps(catalogo_para_js(), ensure_ascii=False),
            "pontos_plano_ia_json": _json.dumps(pontos_plano_ia, ensure_ascii=False),
            "pontos_estado_inicial_json": _json.dumps(estado_inicial, ensure_ascii=False),
            "pontos_save_url": reverse("atendimento_pontos_salvar", args=[patient.pk]),
            "rascunho": rascunho,
            "rascunho_save_url": reverse("atendimento_rascunho_salvar", args=[patient.pk]),
            "mtc_sel_corpo": set(rascunho.get("mtc_lingua_corpo") or []),
            "mtc_sel_saburra": set(rascunho.get("mtc_lingua_saburra") or []),
            "mtc_sel_pulso": set(rascunho.get("mtc_pulso") or []),
            "sessao_aberta": sessao_aberta,
            "outro_aberto": outro_aberto,
            "insumos_lista": insumos_lista,
            "protocolos_custom_sistemicos": custom_sist,
            "protocolos_custom_auriculares": custom_aur,
            "protocolos_custom_misto": custom_misto,
            "protocolos_sistemicos_grupos": protocolos_sistemicos_agrupados(),
            "protocolos_auriculares_lista": protocolos_auriculares(),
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


@login_required
def base_mtc(request):
    """Base de Conhecimento Técnica de MTC & Acupuntura (mapas, pontos, 5 elementos, teoria e auriculoterapia)."""
    import json as _json

    from .base_mtc_data import contexto_base_mtc

    dados = contexto_base_mtc()
    aba = request.GET.get("aba", "mapas")
    if aba not in ("mapas", "pontos", "elementos", "teoria", "auriculoterapia"):
        aba = "mapas"

    ponto_inicial = (request.GET.get("ponto") or "").strip().upper()
    aur_inicial = (request.GET.get("aur") or "").strip().lower()
    prot_aur_inicial = (request.GET.get("prot") or "").strip().lower()
    cods_validos = {p["codigo"] for p in dados["pontos"]}

    return render(
        request,
        "prontuario/base_mtc.html",
        {
            **dados,
            "aba_ativa": aba,
            "ponto_inicial": ponto_inicial,
            "aur_inicial": aur_inicial,
            "prot_aur_inicial": prot_aur_inicial,
            "cods_validos": cods_validos,
            "fichas_completas_qtd": sum(1 for p in dados["pontos"] if p.get("tem_ficha_completa")),
            "kb_pontos_json": _json.dumps(dados["pontos"], ensure_ascii=False),
            "kb_lateral_json": _json.dumps(dados["mapa_lateral"], ensure_ascii=False),
            "kb_cabeca_json": _json.dumps(dados["mapa_cabeca"], ensure_ascii=False),
            "kb_distal_json": _json.dumps(dados["mapa_distal"], ensure_ascii=False),
            "kb_elementos_json": _json.dumps(dados["cinco_elementos"], ensure_ascii=False),
            "kb_auriculo_pontos_json": _json.dumps(dados["auriculo_pontos"], ensure_ascii=False),
            "kb_auriculo_cores_json": _json.dumps(dados["auriculo_cores"], ensure_ascii=False),
            "kb_auriculo_zonas_json": _json.dumps(dados["auriculo_zonas"], ensure_ascii=False),
            "kb_auriculo_protocolos_json": _json.dumps(dados["auriculo_protocolos"], ensure_ascii=False),
        },
    )

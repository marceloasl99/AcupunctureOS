import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.shortcuts import redirect, render
from django.utils import timezone

from agenda.models import Appointment
from comunicacao.models import Message
from pacientes.models import Patient
from prontuario.models import AIRun, Anamnesis

from .forms import KNOWN_SETTINGS, SettingsForm
from .models import Setting


def _semana_consultas():
    """Retorna consultas de hoje + resto da semana agrupadas por dia."""
    hoje = timezone.localdate()
    fim_semana = hoje + datetime.timedelta(days=6)
    qs = (
        Appointment.objects.filter(
            inicio__date__gte=hoje, inicio__date__lte=fim_semana
        )
        .exclude(status__in=["cancelado", "remarcado"])
        .select_related("patient", "pacote")
        .order_by("inicio")
    )
    por_dia = {}
    for a in qs:
        por_dia.setdefault(a.inicio.date(), []).append(a)
    dias = []
    d = hoje
    while d <= fim_semana:
        dias.append({"data": d, "consultas": por_dia.get(d, []), "is_today": d == hoje})
        d += datetime.timedelta(days=1)
    return dias


@login_required
def dashboard(request):
    hoje = timezone.localdate()
    dias = _semana_consultas()
    consultas_hoje = next((d["consultas"] for d in dias if d["is_today"]), [])
    resto_semana = [d for d in dias if not d["is_today"]]
    from prontuario import tasks as atendimento_tasks

    atendimento_tasks.encerrar_inativos()
    atendimento_aberto = atendimento_tasks.atendimento_aberto_de()

    # lembretes: consultas de amanhã com link wa.me pronto (MSG_LEMBRETE)
    from comunicacao import msgs

    amanha = hoje + datetime.timedelta(days=1)
    consultas_amanha = (
        Appointment.objects.filter(
            inicio__date=amanha, status__in=Appointment.STATUS_ATIVOS
        )
        .select_related("patient")
        .order_by("inicio")
    )
    lembretes = []
    for a in consultas_amanha:
        if not a.patient:
            continue
        lembretes.append({
            "a": a,
            "link": msgs.wa_link(
                a.patient, msgs.render("MSG_LEMBRETE", patient=a.patient, appointment=a)
            ),
        })

    context = {
        "hoje_data": hoje,
        "atendimento_aberto": atendimento_aberto,
        "lembretes_amanha": lembretes,
        "consultas_hoje": consultas_hoje,
        "resto_semana": resto_semana,
        "total_pacientes": Patient.objects.count(),
        "mensagens_pendentes": Message.objects.filter(status="pendente").count(),
        "consultas_count": sum(len(d["consultas"]) for d in dias),
        "faltas_mes": Appointment.objects.filter(
            inicio__year=hoje.year, inicio__month=hoje.month, status="faltou"
        ).count(),
        "ai_erro": AIRun.objects.filter(status="erro").count(),
    }
    return render(request, "core/dashboard.html", context)


@login_required
def ajustes(request):
    from ia.providers import PROVIDERS

    acao = request.POST.get("acao", "salvar")
    provider_ctx = {"nome": "", "label": "", "modelos": [], "status": "", "ativo": False}
    teste_resultado = ""

    # campos editáveis de cada provider (chave de API + modelo/URL)
    PROVIDER_EDIT_FIELDS = {
        "claude": ["ANTHROPIC_API_KEY", "CLAUDE_MODEL"],
        "groq": ["GROQ_API_KEY", "GROQ_LLM_MODEL"],
        "openrouter": ["OPENROUTER_API_KEY", "OPENROUTER_MODEL"],
        "openai": ["OPENAI_API_KEY", "OPENAI_MODEL"],
        "ollama": ["OLLAMA_BASE_URL", "OLLAMA_MODEL"],
    }

    if acao in ("salvar_provider", "testar_provider"):
        nome = request.POST.get("provider", "")
        if nome in PROVIDER_EDIT_FIELDS:
            for f in PROVIDER_EDIT_FIELDS[nome]:
                valor = request.POST.get(f.lower(), "").strip()
                # chave de API vazia = manter a atual
                if f.endswith("_API_KEY") and not valor:
                    continue
                meta = next((m for m in KNOWN_SETTINGS if m[0] == f), None)
                Setting.set(
                    f, valor,
                    descricao=meta[1] if meta else f,
                    sensivel=bool(meta and meta[2]),
                )
            if request.POST.get("definir_ativo"):
                Setting.set("LLM_PROVIDER", nome, descricao="Provedor de IA ativo")
                messages.success(request, f"{PROVIDERS[nome]().label} salvo e definido como provedor ativo.")
            else:
                messages.success(request, f"Credenciais de {PROVIDERS[nome]().label} salvas.")
            if acao == "testar_provider":
                prov = PROVIDERS[nome]()
                try:
                    teste_resultado = prov.testar()
                    messages.success(request, f"Teste {prov.label}: {teste_resultado}")
                except Exception as e:  # noqa: BLE001
                    teste_resultado = f"Falhou: {e}"
                    messages.error(request, teste_resultado)
            return redirect("ajustes")

    if acao == "fetch_models":
        nome = request.POST.get("provider", "")
        if nome in PROVIDERS:
            prov = PROVIDERS[nome]()
            provider_ctx.update(
                nome=nome, label=prov.label, ativo=prov.disponivel()
            )
            if prov.disponivel():
                provider_ctx["modelos"] = prov.list_models()
                provider_ctx["status"] = (
                    f"{len(provider_ctx['modelos'])} modelos encontrados"
                    if provider_ctx["modelos"]
                    else "Nenhum modelo retornado (verifique a chave/base URL)"
                )
            else:
                provider_ctx["status"] = "Provedor sem credencial configurada"
    elif acao == "usar_modelo":
        nome = request.POST.get("provider", "")
        modelo = request.POST.get("modelo", "").strip()
        if nome in PROVIDERS and modelo:
            prov = PROVIDERS[nome]()
            Setting.set(prov.model_setting, modelo, descricao=f"Modelo {prov.label}")
            messages.success(request, f"Modelo definido: {modelo} ({prov.label})")
            return redirect("ajustes")
    elif acao == "testar":
        nome = request.POST.get("provider") or Setting.get("LLM_PROVIDER", "claude")
        if nome in PROVIDERS:
            prov = PROVIDERS[nome]()
            provider_ctx.update(nome=nome, label=prov.label, ativo=prov.disponivel())
            try:
                teste_resultado = prov.testar()
                messages.success(request, f"Teste {prov.label}: {teste_resultado}")
            except Exception as e:  # noqa: BLE001
                teste_resultado = f"Falhou: {e}"
                messages.error(request, teste_resultado)

    # status de cada provider para a tabela
    providers_status = []
    provider_ativo = Setting.get("LLM_PROVIDER", "claude") or "claude"
    for nome, cls in PROVIDERS.items():
        prov = cls()
        providers_status.append(
            {
                "nome": nome,
                "label": prov.label,
                "ativo": nome == provider_ativo,
                "configurado": prov.disponivel(),
                "modelo": prov.model,
                "model_setting": prov.model_setting,
            }
        )

    # provider em edição (GET ?edit=<nome>)
    edit_provider = None
    edit_nome = request.GET.get("edit", "")
    if edit_nome in PROVIDER_EDIT_FIELDS:
        prov = PROVIDER_EDIT_FIELDS[edit_nome]
        campos = []
        for f in prov:
            meta = next((m for m in KNOWN_SETTINGS if m[0] == f), None)
            atual = Setting.get(f, "")
            campos.append(
                {
                    "nome": f.lower(),
                    "label": meta[1] if meta else f,
                    "sensivel": bool(meta and meta[2]),
                    "configurado": bool(atual),
                    "valor": "" if meta and meta[2] else atual,
                }
            )
        edit_provider = {
            "nome": edit_nome,
            "label": PROVIDERS[edit_nome]().label,
            "campos": campos,
            "ativo": edit_nome == provider_ativo,
        }

    # templates de WhatsApp configuráveis (com preview usando paciente/agendamento reais)
    from comunicacao import msgs as wa_msgs

    sample_patient = Patient.objects.filter(ativo=True).first()
    sample_apt = (
        Appointment.objects.filter(status="agendado")
        .order_by("inicio")
        .first()
    )
    wa_templates = [
        {
            "tipo": t,
            "label": label,
            "chave": chave,
            "texto": Setting.get(chave) or wa_msgs.DEFAULTS.get(chave, ""),
            "preview": wa_msgs.render(chave, patient=sample_patient, appointment=sample_apt),
        }
        for t, label, chave in wa_msgs.TIPOS
    ]

    if request.method == "POST" and acao == "salvar":
        form = SettingsForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Configurações salvas.")
            return redirect("ajustes")
    elif request.method == "GET" or acao != "salvar":
        form = SettingsForm()
    else:
        form = SettingsForm(request.POST)

    stats = AIRun.objects.aggregate(
        total=Count("id"),
        tokens_in=Sum("tokens_entrada"),
        tokens_out=Sum("tokens_saida"),
        erros=Count("id", filter=Q(status="erro")),
    )
    por_finalidade = (
        AIRun.objects.values("finalidade")
        .annotate(total=Count("id"), tokens=Sum("tokens_entrada") + Sum("tokens_saida"))
        .order_by("-total")
    )
    # logs de IA com filtros
    runs_qs = AIRun.objects.select_related("patient").order_by("-criado_em")
    f_status = request.GET.get("status", "")
    f_finalidade = request.GET.get("finalidade", "")
    if f_status in ("pendente", "concluido", "erro"):
        runs_qs = runs_qs.filter(status=f_status)
    if f_finalidade in dict(AIRun.FINALIDADE_CHOICES):
        runs_qs = runs_qs.filter(finalidade=f_finalidade)
    ultimos_runs = runs_qs[:50]

    # estimativa de custo (referência Claude Haiku ~US$1/Mtok entrada, US$5/Mtok saída)
    tin = stats["tokens_in"] or 0
    tout = stats["tokens_out"] or 0
    custo_usd = (tin / 1_000_000) * 1.0 + (tout / 1_000_000) * 5.0

    # status do serviço de transcrição + uso de disco (mídia/áudios)
    from ia.providers import TRANSCRICAO_PROVIDERS, get_transcription_provider

    transcriber = get_transcription_provider()
    transcricao_info = {
        "ativo": Setting.get("TRANSCRICAO_PROVIDER", "groq") or "groq",
        "providers": TRANSCRICAO_PROVIDERS,
        "disponivel": bool(transcriber and transcriber.disponivel()),
        "label": getattr(transcriber, "label", "nenhum"),
    }
    import os

    from django.conf import settings as djsettings

    media_root = djsettings.MEDIA_ROOT
    media_bytes = 0
    for root, _dirs, files in os.walk(media_root):
        for f in files:
            try:
                media_bytes += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    audios = Anamnesis.objects.exclude(audio__isnull=True).exclude(audio="")
    audio_count = audios.count()
    audio_bytes = 0
    for a in audios.only("audio"):
        try:
            if a.audio and os.path.exists(a.audio.path):
                audio_bytes += os.path.getsize(a.audio.path)
        except (ValueError, OSError):
            pass

    context = {
        "form": form,
        "stats": stats,
        "por_finalidade": por_finalidade,
        "ultimos_runs": ultimos_runs,
        "custo_usd": custo_usd,
        "finalidade_labels": dict(AIRun.FINALIDADE_CHOICES),
        "providers_status": providers_status,
        "provider_ativo": provider_ativo,
        "edit_provider": edit_provider,
        "provider_ctx": provider_ctx,
        "teste_resultado": teste_resultado,
        "f_status": f_status,
        "f_finalidade": f_finalidade,
        "status_choices": [("", "Todos"), ("pendente", "Pendente"), ("concluido", "Concluído"), ("erro", "Erro")],
        "wa_templates": wa_templates,
        "wa_placeholders": ["{nome}", "{data}", "{hora}", "{clinica}", "{assinatura}", "{link}"],
        "transcricao_info": transcricao_info,
        "media_mb": round(media_bytes / 1_048_576, 1),
        "audio_count": audio_count,
        "audio_mb": round(audio_bytes / 1_048_576, 1),
    }
    return render(request, "core/ajustes.html", context)

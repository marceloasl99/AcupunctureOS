import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from agenda.models import Appointment
from comunicacao.models import Message
from pacientes.models import Patient
from prontuario.models import AIRun, Anamnesis

from .forms import KNOWN_SETTINGS, BackupSettingsForm, SettingsForm
from .models import BackupRun, Setting

ABAS_AJUSTES = {"ia", "transcricao", "whatsapp", "pagamentos", "prefs", "logs", "backup", "sistema"}


def _redirect_aba(request):
    """Volta para Ajustes mantendo a aba ativa (?aba=...)."""
    aba = (request.POST.get("aba") or request.GET.get("aba") or "").removeprefix("tab-")
    if aba in ABAS_AJUSTES:
        return redirect(f"/ajustes/?aba={aba}")
    return redirect("ajustes")


def _semana_consultas():
    """Retorna consultas de hoje + resto da semana agrupadas por dia."""
    hoje = timezone.localdate()
    fim_semana = hoje + datetime.timedelta(days=6)
    qs = (
        Appointment.objects.filter(
            inicio__date__gte=hoje, inicio__date__lte=fim_semana, is_bloqueio=False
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
            inicio__date=amanha, status__in=Appointment.STATUS_ATIVOS, is_bloqueio=False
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

    from prontuario.models import SessionNote, TreatmentPlan

    agora = timezone.now()
    proximo_atend = (
        Appointment.objects.filter(
            fim__gte=agora, status__in=Appointment.STATUS_ATIVOS, is_bloqueio=False
        )
        .select_related("patient", "pacote")
        .order_by("inicio")
        .first()
    )
    proximo_wa = (
        msgs.wa_link(
            proximo_atend.patient,
            msgs.render("MSG_LEMBRETE", patient=proximo_atend.patient, appointment=proximo_atend),
        )
        if proximo_atend and proximo_atend.patient and proximo_atend.patient.telefone
        else ""
    )
    cobrancas_pendentes = list(
        SessionNote.objects.filter(cobranca_pendente=True)
        .select_related("patient")
        .order_by("-data", "-criado_em")[:5]
    )
    planos_propostos = list(
        TreatmentPlan.objects.filter(status="proposto")
        .select_related("patient")
        .order_by("-criado_em")[:5]
    )

    context = {
        "hoje_data": hoje,
        "atendimento_aberto": atendimento_aberto,
        "proximo_atendimento": proximo_atend,
        "proximo_wa": proximo_wa,
        "cobrancas_pendentes": cobrancas_pendentes,
        "planos_propostos": planos_propostos,
        "lembretes_amanha": lembretes,
        "consultas_hoje": consultas_hoje,
        "resto_semana": resto_semana,
        "total_pacientes": Patient.objects.count(),
        "mensagens_pendentes": Message.objects.filter(status="pendente").count(),
        "consultas_count": sum(len(d["consultas"]) for d in dias),
        "faltas_mes": Appointment.objects.filter(
            inicio__year=hoje.year, inicio__month=hoje.month, status="faltou", is_bloqueio=False
        ).count(),
        "ai_erro": AIRun.objects.filter(status="erro").count(),
    }
    return render(request, "core/dashboard.html", context)


def _destinos_badges(destinos: str):
    """Converte 'email:enviado, ftp:ERRO ...' em badges para o histórico."""
    if not destinos or destinos == "somente local":
        return [{"label": "local", "cls": "bg-secondary", "title": "ficou só no servidor"}]
    badges = []
    for parte in destinos.split(","):
        parte = parte.strip()
        if not parte:
            continue
        if parte.startswith("email:"):
            ok = "ERRO" not in parte
            badges.append({"label": "✉️ e-mail", "cls": "bg-success" if ok else "bg-danger", "title": parte})
        elif parte.startswith("ftp:"):
            ok = "ERRO" not in parte
            badges.append({"label": "FTP", "cls": "bg-primary" if ok else "bg-danger", "title": parte})
        elif parte.startswith("restaurado") or parte.startswith("restaurando"):
            badges.append({"label": "↩️ restore", "cls": "bg-warning text-dark", "title": parte})
    return badges or [{"label": destinos, "cls": "bg-secondary", "title": destinos}]


def _insumos_cfg_grupos() -> list:
    """Materiais agrupados por categoria para a config de insumos do atendimento."""
    from estoque.models import Material

    grupos = []
    atual = None
    for m in Material.objects.filter(ativo=True).order_by("categoria", "nome"):
        cat = m.get_categoria_display()
        if cat != atual:
            grupos.append({"categoria": cat, "materiais": []})
            atual = cat
        grupos[-1]["materiais"].append(m)
    return grupos


def _wa_api_status() -> dict:
    from comunicacao import whatsapp_api

    c = whatsapp_api._cfg()
    return {
        "ativo": c["ativo"],
        "configurado": whatsapp_api.configurado(),
        "phone_number_id": c["phone_number_id"],
    }


def _estimativa_backup(media_bytes: int) -> dict:
    """Estimativa de tamanho por modo: último backup real de cada tipo,
    ou estimativa pelos dados atuais (banco + mídia) se ainda não houver."""
    from django.db import connection

    out = {"completo": None, "simples": None, "db_mb": 0.0, "media_mb": round(media_bytes / 1_048_576, 2)}
    try:
        with connection.cursor() as cur:
            cur.execute("SELECT pg_database_size(current_database())")
            out["db_mb"] = round(cur.fetchone()[0] / 1_048_576, 2)
    except Exception:  # noqa: BLE001
        pass
    for modo in ("completo", "simples"):
        ultimo = (
            BackupRun.objects.filter(tipo="backup", modo=modo, status="concluido", tamanho_mb__gt=0)
            .order_by("-criado_em")
            .first()
        )
        out[modo] = ultimo.tamanho_mb if ultimo else None
    if out["completo"] is None and out["simples"] is None:
        # sem histórico: estima pelo volume atual (dump comprime ~10x)
        out["simples"] = round(out["db_mb"] / 10, 2) or 0.04
        out["completo"] = round(out["simples"] + out["media_mb"] / 3, 2)

    def _fmt(mb):
        if mb is None:
            return "—"
        if mb < 0.1:
            return f"~{round(mb * 1024)} KB"
        return f"~{mb:.1f} MB"

    out["simples_txt"] = _fmt(out["simples"])
    out["completo_txt"] = _fmt(out["completo"])
    out["base"] = "último backup gerado" if (
        BackupRun.objects.filter(tipo="backup", modo="simples", status="concluido").exists()
        or BackupRun.objects.filter(tipo="backup", modo="completo", status="concluido").exists()
    ) else "estimativa pelos dados atuais"
    return out


def _proximo_backup() -> str:
    """Descrição do próximo backup agendado (ex.: 'amanhã às 03:17')."""
    if Setting.get("BACKUP_ATIVO", "0") != "1":
        return ""
    try:
        hora = int(Setting.get("BACKUP_HORA", "3") or 3)
    except ValueError:
        hora = 3
    agora = timezone.localtime()
    hoje_cand = agora.replace(hour=hora, minute=17, second=0, microsecond=0)
    if hoje_cand > agora:
        return f"hoje às {hora:02d}:17"
    if Setting.get("BACKUP_FREQ", "diario") == "semanal":
        prox = hoje_cand + datetime.timedelta(days=(6 - hoje_cand.weekday()) % 7 or 7)
        return prox.strftime("%d/%m às %H:%M")
    return f"amanhã às {hora:02d}:17"


@login_required
def ajustes(request):
    from ia.providers import PROVIDERS

    from . import backup as backup_mod

    acao = request.POST.get("acao", "salvar")
    provider_ctx = {"nome": "", "label": "", "modelos": [], "status": "", "ativo": False}
    teste_resultado = ""

    # campos editáveis de cada provider (modelo/URL; chaves vão na seção própria)
    PROVIDER_EDIT_FIELDS = {
        "claude": ["CLAUDE_MODEL"],
        "groq": ["GROQ_LLM_MODEL"],
        "openrouter": ["OPENROUTER_MODEL", "OPENROUTER_ONLY_FREE"],
        "openai": ["OPENAI_MODEL"],
        "nvidia": ["NVIDIA_MODEL"],
        "ollama": ["OLLAMA_BASE_URL", "OLLAMA_MODEL"],
    }
    # campos booleanos (checkbox) em vez de texto
    PROVIDER_CHECK_FIELDS = {"OPENROUTER_ONLY_FREE"}

    def _save_provider_keys(nome):
        """Persiste as chaves de API editáveis do card (k_* indexados)."""
        import json as _json

        prov = PROVIDERS[nome]()
        if "k_rows" not in request.POST:
            return
        stored = prov.key_entries
        n_rows = int(request.POST.get("k_rows", "0") or 0)
        new_entries = []
        for i in range(n_rows):
            if request.POST.get(f"k_del_{i}") == "1":
                continue
            label = (request.POST.get(f"k_label_{i}", "") or "").strip()
            key = (request.POST.get(f"k_key_{i}", "") or "").strip()
            ativo = request.POST.get(f"k_on_{i}") == "1"
            kid = request.POST.get(f"k_id_{i}", "")
            if kid.startswith("new"):
                if not key:
                    continue
                new_entries.append(
                    {"id": kid, "label": label or f"Chave {len(new_entries) + 1}", "key": key, "ativo": ativo}
                )
            else:
                try:
                    old = stored[int(kid)]
                except (ValueError, IndexError):
                    continue
                if not key:
                    key = old.get("key", "")
                if not key:
                    continue
                new_entries.append(
                    {
                        "id": old.get("id") or f"k{len(new_entries) + 1}",
                        "label": label or old.get("label", ""),
                        "key": key,
                        "ativo": ativo,
                    }
                )
        ks = prov.keys_setting
        if ks:
            Setting.set(ks, _json.dumps(new_entries), descricao=f"Chaves de API {prov.label}", sensivel=True)
        # sincroniza a chave legada com a primeira ativa (transcrição usa GROQ_API_KEY)
        if prov.api_key_setting:
            first = next((e["key"] for e in new_entries if e.get("ativo")), "")
            Setting.set(prov.api_key_setting, first, descricao=f"Chave {prov.label}", sensivel=True)

    if acao == "salvar_pre_anamnese":
        ativa = "1" if request.POST.get("pre_anamnese_ativa") == "1" else "0"
        Setting.set("PRE_ANAMNESE_ATIVA", ativa, descricao="Habilita link externo de pré-anamnese (24h)")
        messages.success(
            request,
            "Pré-anamnese externa ATIVADA." if ativa == "1" else "Pré-anamnese externa DESATIVADA (uso 100% interno).",
        )
        return _redirect_aba(request)

    if acao == "limpar_falhas_worker":
        from django_q.models import Failure

        n, _ = Failure.objects.all().delete()
        messages.success(request, f"{n} tarefa(s) com falha removida(s) da fila.")
        return _redirect_aba(request)

    if acao == "testar_smtp":
        from . import backup as _bkp

        try:
            ok, det = _bkp.testar_email()
            messages.success(request, f"SMTP OK: {det}") if ok else messages.error(request, f"SMTP falhou: {det}")
        except Exception as e:
            messages.error(request, f"SMTP falhou: {e}")
        return _redirect_aba(request)

    if acao == "ativar_provider":
        nome = request.POST.get("provider", "")
        if nome in PROVIDERS:
            Setting.set("LLM_PROVIDER", nome, descricao="Provedor de IA ativo")
            messages.success(request, f"{PROVIDERS[nome]().label} agora é o provedor ativo.")
        return _redirect_aba(request)

    if acao == "excluir_provider":
        nome = request.POST.get("provider", "")
        if nome in PROVIDERS:
            prov = PROVIDERS[nome]()
            for f in PROVIDER_EDIT_FIELDS[nome]:
                Setting.objects.filter(chave=f).delete()
            Setting.objects.filter(chave=prov.keys_setting).delete()
            if prov.api_key_setting:
                Setting.objects.filter(chave=prov.api_key_setting).delete()
            if Setting.get("LLM_PROVIDER", "") == nome:
                # cai para o primeiro provider ainda configurado
                fallback = "claude"
                for n2, c2 in PROVIDERS.items():
                    if n2 != nome and c2().disponivel():
                        fallback = n2
                        break
                Setting.set("LLM_PROVIDER", fallback, descricao="Provedor de IA ativo")
            messages.success(request, f"{prov.label} removido (credenciais e modelo apagados).")
        return _redirect_aba(request)

    if acao in ("salvar_provider", "testar_provider"):
        nome = request.POST.get("provider", "")
        if nome in PROVIDER_EDIT_FIELDS:
            for f in PROVIDER_EDIT_FIELDS[nome]:
                valor = request.POST.get(f.lower(), "").strip()
                # chave de API legada vazia = manter a atual
                if f.endswith("_API_KEY") and not valor:
                    continue
                meta = next((m for m in KNOWN_SETTINGS if m[0] == f), None)
                Setting.set(
                    f, valor,
                    descricao=meta[1] if meta else f,
                    sensivel=bool(meta and meta[2]),
                )
            if nome != "ollama":
                _save_provider_keys(nome)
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
            return _redirect_aba(request)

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
            return _redirect_aba(request)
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
                "n_keys": len([e for e in prov.key_entries if e.get("ativo", True)]),
            }
        )

    # provider em edição (GET ?edit=<nome>)
    edit_provider = None
    edit_nome = request.GET.get("edit", "")
    if edit_nome in PROVIDER_EDIT_FIELDS:
        prov_cls = PROVIDERS[edit_nome]()
        campos = []
        for f in PROVIDER_EDIT_FIELDS[edit_nome]:
            meta = next((m for m in KNOWN_SETTINGS if m[0] == f), None)
            atual = Setting.get(f, "")
            campos.append(
                {
                    "nome": f.lower(),
                    "label": meta[1] if meta else f,
                    "sensivel": bool(meta and meta[2]),
                    "check": f in PROVIDER_CHECK_FIELDS,
                    "valor": "1" if atual == "1" else atual,
                }
            )
        n_stored = len(prov_cls.key_entries)
        keys = [
            {
                "i": i,
                "id": str(i),
                "label": e.get("label", ""),
                "tail": e.get("key", "")[-4:],
                "ativo": e.get("ativo", True),
            }
            for i, e in enumerate(prov_cls.key_entries)
        ]
        edit_provider = {
            "nome": edit_nome,
            "label": prov_cls.label,
            "campos": campos,
            "ativo": edit_nome == provider_ativo,
            "keys": keys,
            "new_rows": [n_stored, n_stored + 1],
            "n_rows": n_stored + 2,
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

    backup_form = BackupSettingsForm(initial=BackupSettingsForm.initials())

    # histórico de backups: paginação + totais do servidor
    from django.core.paginator import Paginator
    _bkp_qs = BackupRun.objects.order_by("-criado_em")
    _backup_page = Paginator(_bkp_qs, 20).get_page(request.GET.get("bkp_page", 1))
    _bkp_files = BackupRun.objects.filter(tipo="backup", arquivo__gt="")
    _bkp_total = _bkp_files.count()
    _bkp_mb = sum(r.tamanho_mb or 0 for r in _bkp_files)
    _dias_ret = int(Setting.get("BACKUP_RETENCAO", "30") or 30)
    _bkp_antigos = _bkp_files.filter(
        criado_em__lt=timezone.now() - datetime.timedelta(days=_dias_ret),
        status__in=("concluido", "erro"),
    ).count()

    if request.method == "POST" and acao == "salvar_senha_zip":
        senha = request.POST.get("senha_zip", "").strip()
        if len(senha) < 8:
            messages.error(request, "Senha muito curta — use ao menos 8 caracteres.")
        else:
            Setting.set("BACKUP_SENHA", senha, descricao="Senha do backup zip", sensivel=True)
            messages.success(request, "Senha do backup atualizada — vale para os próximos backups gerados.")
        return _redirect_aba(request)

    if request.method == "POST" and acao == "insumos_atendimento":
        from estoque.models import Material

        marcados = set(request.POST.getlist("insumo_on"))
        for m in Material.objects.all():
            m.mostrar_atendimento = str(m.pk) in marcados
            m.save(update_fields=["mostrar_atendimento"])
        messages.success(request, "Insumos do atendimento atualizados.")
        return _redirect_aba(request)

    if request.method == "POST" and acao == "salvar_backup":
        backup_form = BackupSettingsForm(request.POST)
        if backup_form.is_valid():
            backup_form.save()
            from .backup import sincronizar_agendamento

            sincronizar_agendamento()
            messages.success(request, "Configurações de backup salvas.")
            return _redirect_aba(request)
        messages.error(request, "Verifique os campos de backup.")
    elif request.method == "POST" and acao == "testar_whatsapp":
        from comunicacao import whatsapp_api

        ok, det = whatsapp_api.testar_conexao()
        (messages.success if ok else messages.error)(request, f"WhatsApp API: {det}")
        return _redirect_aba(request)
    elif request.method == "POST" and acao == "testar_backup":
        destino = request.POST.get("destino", "")
        from . import backup as backup_mod

        try:
            if destino == "email":
                ok, det = backup_mod.testar_email()
            elif destino == "ftp":
                ok, det = backup_mod.testar_ftp()
            else:
                ok, det = False, "destino inválido"
        except Exception as e:  # noqa: BLE001
            ok, det = False, str(e)[:300]
        (messages.success if ok else messages.error)(
            request, f"Teste {destino or '?'}: {det}"
        )
        return _redirect_aba(request)

    if request.method == "POST" and acao == "salvar":
        form = SettingsForm(request.POST)
        if form.is_valid():
            form.save()
            from .backup import sincronizar_agendamento

            sincronizar_agendamento()
            messages.success(request, "Configurações salvas.")
            return _redirect_aba(request)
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
    for root, dirs, files in os.walk(media_root):
        dirs[:] = [d for d in dirs if d not in ("whisper_models", ".locks")]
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

    # Saúde do sistema / worker django-q
    from django_q.models import Failure, Success

    worker_ult_ok = Success.objects.order_by("-stopped").values_list("stopped", flat=True).first()
    worker_falhas = list(Failure.objects.order_by("-stopped")[:10])
    worker_falhas_count = Failure.objects.count()

    context = {
        "worker_ult_ok": worker_ult_ok,
        "worker_falhas": worker_falhas,
        "worker_falhas_count": worker_falhas_count,
        "pre_anamnese_ativa": Setting.get("PRE_ANAMNESE_ATIVA", "0") == "1",
        "https_only_ativo": getattr(djsettings, "HTTPS_ONLY", False),
        "is_https_request": request.is_secure(),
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
        "backup_runs": [
            {**{f: getattr(r, f) for f in ("pk", "tipo", "modo", "status", "arquivo", "tamanho_mb", "destinos", "erro", "criado_em")},
             "badges": _destinos_badges(r.destinos),
             "mensal": (timezone.now() - r.criado_em).days
                       > int(Setting.get("BACKUP_RETENCAO", "30") or 30)}
            for r in _backup_page.object_list
        ],
        "bkp_page": _backup_page,
        "bkp_total": _bkp_total,
        "bkp_mb": round(_bkp_mb, 1),
        "bkp_antigos": _bkp_antigos,
        "backup_retencao_dias": _dias_ret,
        "backup_ativo": Setting.get("BACKUP_ATIVO", "0") == "1",
        "backup_frequencia": Setting.get("BACKUP_FREQ", "diario"),
        "backup_hora": Setting.get("BACKUP_HORA", "3"),
        "backup_email": Setting.get("BACKUP_EMAIL", "0") == "1",
        "backup_ftp": Setting.get("BACKUP_FTP", "0") == "1",
        "backup_ftp_host": Setting.get("BACKUP_FTP_HOST", ""),
        "backup_form": backup_form,
        "backup_senha_em": (
            Setting.objects.filter(chave="BACKUP_SENHA")
            .values_list("atualizado_em", flat=True).first()
        ),
        "backup_proximo": _proximo_backup(),
        "wa_api": _wa_api_status(),
        "restore_em_andamento": backup_mod.restauracao_em_andamento(),
        "bkp_estimativa": _estimativa_backup(media_bytes),
        "insumos_cfg": _insumos_cfg_grupos(),
    }
    return render(request, "core/ajustes.html", context)


@login_required
def backup_gerar(request):
    """Gera backup manual agora (síncrono) e volta para os Ajustes."""
    from .backup import run_backup

    tipo = request.POST.get("tipo_backup", "")
    incluir_media = {"completo": True, "simples": False}.get(tipo)
    run = run_backup(incluir_media=incluir_media)
    if run.status == "concluido":
        messages.success(
            request,
            f"Backup gerado: {run.arquivo} ({run.tamanho_mb} MB) — {run.destinos}.",
        )
    else:
        messages.error(request, f"Backup falhou: {run.erro}")
    return _redirect_aba(request)


@login_required
def backup_restaurar(request, pk):
    """Restaura um backup — operação destrutiva, exige digitar RESTAURAR."""
    from django_q.tasks import async_task

    from .backup import restauracao_em_andamento

    origem = get_object_or_404(BackupRun, pk=pk, tipo="backup", status="concluido")
    if not origem.arquivo:
        messages.error(request, "Este backup não possui arquivo para restaurar.")
        return _redirect_aba(request)
    if request.method != "POST" or request.POST.get("confirmar", "").strip().upper() != "RESTAURAR":
        messages.error(request, "Restauração cancelada — é preciso digitar RESTAURAR para confirmar.")
        return _redirect_aba(request)
    if restauracao_em_andamento():
        messages.error(request, "Já existe uma restauração em andamento — aguarde concluir.")
        return _redirect_aba(request)

    async_task("core.backup.restaurar_backup_task", origem.pk)
    messages.warning(
        request,
        f"Restauração de {origem.arquivo} iniciada — os dados atuais serão "
        "substituídos. Acompanhe o resultado no histórico abaixo. Evite usar "
        "o sistema durante o processo.",
    )
    return _redirect_aba(request)


@login_required
def backup_excluir(request, pk):
    """Exclui um backup do servidor (arquivo .zip + registro no histórico)."""
    from .backup import BACKUP_DIR, restauracao_em_andamento

    run = get_object_or_404(BackupRun, pk=pk, tipo="backup")
    if request.method != "POST":
        return _redirect_aba(request)
    if restauracao_em_andamento():
        messages.error(request, "Aguarde a restauração em andamento terminar antes de excluir backups.")
        return _redirect_aba(request)
    if run.arquivo:
        try:
            (BACKUP_DIR / run.arquivo).unlink(missing_ok=True)
        except OSError as e:
            messages.error(request, f"Não foi possível apagar o arquivo: {e}")
            return _redirect_aba(request)
    nome = run.arquivo or f"backup #{run.pk}"
    run.delete()
    messages.success(request, f"Backup excluído do servidor: {nome}")
    return _redirect_aba(request)


@login_required
def backup_limpar_antigos(request):
    """Apaga do servidor os backups mais antigos que N dias (padrão 30)."""
    from .backup import BACKUP_DIR, restauracao_em_andamento

    if request.method != "POST":
        return _redirect_aba(request)
    if restauracao_em_andamento():
        messages.error(request, "Aguarde a restauração em andamento terminar.")
        return _redirect_aba(request)
    try:
        dias = int(request.POST.get("dias", "30") or 30)
    except ValueError:
        dias = 30
    limite = timezone.now() - datetime.timedelta(days=dias)
    antigos = BackupRun.objects.filter(
        tipo="backup", arquivo__gt="", criado_em__lt=limite,
        status__in=("concluido", "erro"),
    )
    apagados = 0
    for run in antigos:
        try:
            (BACKUP_DIR / run.arquivo).unlink(missing_ok=True)
        except OSError:
            pass
        run.delete()
        apagados += 1
    if apagados:
        messages.success(request, f"{apagados} backup(s) com mais de {dias} dias removidos do servidor.")
    else:
        messages.info(request, f"Nenhum backup com mais de {dias} dias encontrado.")
    return _redirect_aba(request)


@login_required
def backup_download(request, pk):
    """Baixa o arquivo .zip de uma execução de backup."""
    from django.http import FileResponse

    from .backup import BACKUP_DIR

    run = get_object_or_404(BackupRun, pk=pk)
    path = BACKUP_DIR / run.arquivo
    if not path.exists():
        messages.error(request, "Arquivo de backup não encontrado no servidor.")
        return _redirect_aba(request)
    return FileResponse(open(path, "rb"), as_attachment=True, filename=run.arquivo)


@login_required
def ajuda(request):
    return render(request, "core/ajuda.html")


@login_required
def processamento_status(request):
    """JSON: tarefas de IA/Whisper em execução agora (para o indicador do menu)."""
    from .processamento import contagem
    from comunicacao.models import Message

    fila = Message.objects.filter(direction="entrada", status="recebido")
    fila_saida = Message.objects.filter(direction="saida", status="pendente")
    return JsonResponse(
        {
            "ia": contagem("PROC_IA"),
            "whisper": contagem("PROC_WHISPER"),
            "msgs_pendentes": fila.count() + fila_saida.count(),
            "msgs_urgentes": fila.filter(urgente=True).count(),
        }
    )


@login_required
def seguranca_2fa(request):
    """Configuração de 2FA (TOTP) e códigos de recuperação."""
    from . import auth_security as sec
    from .models import Setting

    ativo = sec.twofa_ativo()
    novos_codigos = None
    pendente_secret = request.session.get("acuos_2fa_pending_secret", "")

    if request.method == "POST":
        acao = request.POST.get("acao", "")
        if acao == "iniciar" and not ativo:
            pendente_secret = sec.gerar_segredo_totp()
            request.session["acuos_2fa_pending_secret"] = pendente_secret
        elif acao == "ativar" and not ativo:
            codigo = request.POST.get("codigo", "").strip()
            if pendente_secret and sec.verificar_totp(pendente_secret, codigo):
                Setting.set("AUTH_2FA_SECRET", pendente_secret, descricao="Segredo TOTP 2FA", sensivel=True)
                Setting.set("AUTH_2FA_ATIVO", "1", descricao="2FA TOTP ativo")
                novos_codigos = sec.gerar_codigos_recuperacao(8)
                sec.salvar_codigos_recuperacao(novos_codigos)
                request.session[sec.SESSION_2FA_KEY] = True
                request.session.pop("acuos_2fa_pending_secret", None)
                ativo = True
                pendente_secret = ""
                messages.success(request, "2FA (TOTP) ativado! Guarde seus códigos de recuperação.")
            else:
                messages.error(request, "Código TOTP inválido. Confira o app autenticador e tente novamente.")
        elif acao == "regenerar_codigos" and ativo:
            novos_codigos = sec.gerar_codigos_recuperacao(8)
            sec.salvar_codigos_recuperacao(novos_codigos)
            messages.success(request, "Novos códigos de recuperação gerados (os anteriores foram invalidados).")
        elif acao == "desativar" and ativo:
            if sec.validar_codigo_2fa(request.POST.get("codigo", "").strip()):
                Setting.set("AUTH_2FA_ATIVO", "0", descricao="2FA TOTP ativo")
                Setting.set("AUTH_2FA_SECRET", "", descricao="Segredo TOTP 2FA", sensivel=True)
                Setting.set("AUTH_2FA_RECOVERY", "[]", descricao="Hashes códigos recuperação 2FA", sensivel=True)
                request.session.pop(sec.SESSION_2FA_KEY, None)
                ativo = False
                messages.success(request, "2FA desativado.")
            else:
                messages.error(request, "Informe um código TOTP ou de recuperação válido para desativar.")

    qr_html = ""
    if not ativo and pendente_secret:
        qr_html = sec.qr_svg(sec.otpauth_uri(pendente_secret, request.user.get_username()))

    return render(
        request,
        "core/2fa_setup.html",
        {
            "ativo": ativo,
            "pendente_secret": pendente_secret,
            "qr_svg": qr_html,
            "novos_codigos": novos_codigos,
            "codigos_restantes": sec.qtd_codigos_restantes() if ativo else 0,
        },
    )


@login_required
def verificar_2fa(request):
    """Tela de desafio 2FA após login."""
    from . import auth_security as sec

    if not sec.twofa_ativo() or request.session.get(sec.SESSION_2FA_KEY):
        return redirect("dashboard")

    nxt = request.GET.get("next") or request.POST.get("next") or "/"
    if not nxt.startswith("/") or nxt.startswith("//"):
        nxt = "/"

    if request.method == "POST":
        codigo = request.POST.get("codigo", "").strip()
        if sec.validar_codigo_2fa(codigo):
            request.session[sec.SESSION_2FA_KEY] = True
            return redirect(nxt)
        messages.error(request, "Código inválido. Use o app autenticador ou um código de recuperação.")

    return render(request, "core/2fa_verify.html", {"next": nxt})


@login_required
def busca_rapida(request):
    """JSON para paleta de comandos global (Ctrl+K)."""
    import re
    import unicodedata

    from django.urls import reverse

    def _norm(s):
        return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()

    q = (request.GET.get("q") or "").strip()
    qn = _norm(q)
    qd = re.sub(r"\D", "", q)

    acoes = [
        {"label": "▶ Iniciar atendimento", "sub": "Abrir nova sessão", "url": reverse("atendimento_iniciar")},
        {"label": "+ Novo agendamento", "sub": "Agenda", "url": reverse("appointment_create")},
        {"label": "+ Novo paciente", "sub": "Cadastro", "url": reverse("patient_create")},
        {"label": "+ Nova transação", "sub": "Financeiro", "url": reverse("transaction_create")},
        {"label": "⏳ Lista de espera", "sub": "Encaixes", "url": reverse("agenda_lista_espera")},
        {"label": "📚 Protocolos MTC", "sub": "Biblioteca pessoal", "url": reverse("protocolo_list")},
        {"label": "📖 Base de Conhecimento MTC", "sub": "Mapas, pontos, teoria e auriculoterapia", "url": reverse("base_mtc")},
        {"label": "🗺️ Mapas Anatômicos MTC", "sub": "Base MTC — 5 ângulos", "url": "/prontuario/base-mtc/?aba=mapas"},
        {"label": "☯️ 5 Elementos MTC", "sub": "Base MTC — Wu Xing", "url": "/prontuario/base-mtc/?aba=elementos"},
        {"label": "👂 Auriculoterapia (Orelha)", "sub": "Base MTC — 34 pontos e protocolos", "url": "/prontuario/base-mtc/?aba=auriculoterapia"},
        {"label": "📈 Indicadores (BI)", "sub": "Financeiro", "url": reverse("financeiro_bi")},
        {"label": "📒 Resumo contábil", "sub": "Fiscal / CSV", "url": reverse("fiscal_contabil")},
        {"label": "💾 Backup", "sub": "Ajustes", "url": "/ajustes/?aba=backup"},
        {"label": "🩺 Saúde do sistema", "sub": "Ajustes", "url": "/ajustes/?aba=sistema"},
        {"label": "🔐 Segurança / 2FA", "sub": "TOTP", "url": reverse("seguranca_2fa")},
    ]

    items = []
    if q:
        for p in Patient.objects.filter(ativo=True).order_by("nome"):
            if (
                qn in _norm(p.nome)
                or qn in _norm(p.codigo)
                or (qd and qd in re.sub(r"\D", "", p.telefone or ""))
            ):
                items.append({
                    "label": f"👤 {p.nome}",
                    "sub": p.codigo,
                    "url": reverse("patient_detail", args=[p.pk]),
                })
                if len(items) >= 8:
                    break
        for a in acoes:
            if qn in _norm(a["label"]) or qn in _norm(a["sub"]):
                items.append(a)
    else:
        items = acoes

    return JsonResponse({"items": items[:14]})


def robots_txt(request):
    """Impede indexação por mecanismos de busca quando publicado atrás do NPM."""
    from django.http import HttpResponse

    return HttpResponse("User-agent: *\nDisallow: /\n", content_type="text/plain")

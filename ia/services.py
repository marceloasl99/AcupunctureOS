import functools
import hashlib
import json
import logging

from django.utils import timezone

from core.processamento import finalizar as _proc_finalizar
from core.processamento import iniciar as _proc_iniciar

from pacientes.models import Patient
from prontuario.models import AIRun

from .providers import (
    AIProviderError,
    get_llm_provider,
    get_transcription_provider,
)

logger = logging.getLogger(__name__)


def _processando(chave):
    """Marca a task como em processamento para o indicador do menu."""

    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            _proc_iniciar(chave)
            try:
                return fn(*args, **kwargs)
            finally:
                _proc_finalizar(chave)

        return wrapper

    return deco


def pseudonimizar_paciente(patient: Patient) -> dict:
    """Monta payload clínico sem identificadores diretos (LGPD)."""
    idade = patient.idade
    alertas = patient.alertas_seguranca
    return {
        "paciente_ref": f"P#{patient.pk}",
        "sexo": patient.get_sexo_display() or None,
        "alertas_seguranca": alertas or None,
        "observacoes_clinicas": (patient.observacoes or "")[:800] or None,
        "faixa_etaria": (
            "<18" if idade is not None and idade < 18
            else "18-39" if idade is not None and idade < 40
            else "40-59" if idade is not None and idade < 60
            else "60+" if idade is not None
            else None
        ),
    }


def _resumo_input_sem_dados_sensiveis(finalidade: str, user_prompt: str) -> str:
    """Metadados técnicos do input — sem gravar conteúdo clínico em claro."""
    n_chars = len(user_prompt or "")
    n_linhas = len((user_prompt or "").splitlines())
    return f"finalidade={finalidade} | chars={n_chars} | linhas={n_linhas}"


def registrar_ai_run(patient, finalidade, system_prompt, user_prompt, resultado, modelo=""):
    meta = resultado.get("_meta", {})
    run = AIRun.objects.create(
        patient=patient,
        finalidade=finalidade,
        modelo=modelo or meta.get("modelo", ""),
        provider=meta.get("provider", ""),
        prompt_hash=hashlib.sha256(
            (system_prompt + user_prompt).encode()
        ).hexdigest()[:16],
        tokens_entrada=resultado.get("_meta", {}).get("tokens_entrada", 0),
        tokens_saida=resultado.get("_meta", {}).get("tokens_saida", 0),
        input_resumo=_resumo_input_sem_dados_sensiveis(finalidade, user_prompt),
        status="concluido",
        concluido_em=timezone.now(),
    )
    run.output = {k: v for k, v in resultado.items() if k != "_meta"}
    run.save(update_fields=["output"])
    return run


def registrar_erro(patient, finalidade, erro_msg, provider=""):
    return AIRun.objects.create(
        patient=patient,
        finalidade=finalidade,
        status="erro",
        provider=provider,
        erro=str(erro_msg)[:2000],
        concluido_em=timezone.now(),
    )


@_processando("PROC_WHISPER")
def transcrever_e_estruturar_anamnese(anamnesis_id: int):
    """Task assíncrona: transcreve áudio (se houver) e estrutura a anamnese via LLM."""
    from prontuario.models import Anamnesis

    anamnesis = Anamnesis.objects.select_related("patient").get(pk=anamnesis_id)
    llm = get_llm_provider()

    if anamnesis.audio:
        transcriber = get_transcription_provider()
        if transcriber is None:
            registrar_erro(
                anamnesis.patient,
                "transcricao",
                "Nenhum serviço de transcrição configurado. "
                "Cadastre GROQ_API_KEY nos Ajustes ou cole a transcrição manualmente.",
            )
        else:
            try:
                audio = anamnesis.audio.open("rb").read()
                ext = anamnesis.audio.name.rsplit(".", 1)[-1] or "webm"
                content_type = {
                    "webm": "audio/webm",
                    "ogg": "audio/ogg",
                    "mp3": "audio/mpeg",
                    "mp4": "audio/mp4",
                    "m4a": "audio/mp4",
                    "wav": "audio/wav",
                }.get(ext, "audio/webm")
                transcricao = transcriber.transcrever_audio(
                    audio, f"audio.{ext}", content_type
                )
                anamnesis.transcricao = transcricao
                anamnesis.save(update_fields=["transcricao"])
                AIRun.objects.create(
                    patient=anamnesis.patient,
                    finalidade="transcricao",
                    modelo=transcriber.whisper_model,
                    provider=f"whisper-{transcriber.name}",
                    status="concluido",
                    concluido_em=timezone.now(),
                )
                _expurgar_audio_se_configurado(anamnesis)
            except AIProviderError as e:
                registrar_erro(
                    anamnesis.patient, "transcricao", e,
                    provider=f"whisper-{getattr(transcriber, 'name', 'groq')}",
                )
                logger.warning("Falha na transcrição da anamnese %s: %s", anamnesis_id, e)

    if not anamnesis.transcricao:
        return anamnesis.pk, None

    from .prompts import PROMPT_ESTRUTURAR_ANAMNESE

    patient = anamnesis.patient
    contexto = pseudonimizar_paciente(patient)
    user_prompt = (
        f"Contexto do paciente (pseudonimizado): {json.dumps(contexto, ensure_ascii=False)}\n\n"
        f"Transcrição da anamnese conduzida:\n{anamnesis.transcricao}\n\n"
        "Extraia e estruture as respostas nos campos do schema JSON. "
        "Use null para informações não mencionadas. Não invente dados."
    )
    try:
        resultado = llm.completar(PROMPT_ESTRUTURAR_ANAMNESE, user_prompt, json_mode=True)
    except AIProviderError as e:
        registrar_erro(patient, "resumo_anamnese", e, provider=llm.name)
        return anamnesis.pk, None
    run = registrar_ai_run(
        patient, "resumo_anamnese", PROMPT_ESTRUTURAR_ANAMNESE, user_prompt, resultado
    )

    payload = {k: v for k, v in resultado.items() if k != "_meta"}
    # Mescla sobre o que já foi preenchido manualmente — a IA só preenche
    # campos com conteúdo; respostas do roteiro não são sobrescritas por vazio.
    payload = _mesclar_payload(anamnesis.payload or {}, payload)
    anamnesis.payload = payload
    anamnesis.status = "rascunho"
    anamnesis.save(update_fields=["payload", "status"])
    return anamnesis.pk, run.pk


def _mesclar_payload(base: dict, novo: dict) -> dict:
    """Sobrepõe `novo` em `base` ignorando valores vazios do LLM."""
    for k, v in novo.items():
        if v in (None, "", [], {}):
            continue
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            base[k] = _mesclar_payload(base[k], v)
        else:
            base[k] = v
    return base


@_processando("PROC_IA")
def gerar_ajuste_pos_sessao(session_note_id: int):
    """Task: após uma sessão, propõe nova versão do plano considerando a evolução."""
    from prontuario.models import Anamnesis, SessionNote, TreatmentPlan

    try:
        note = SessionNote.objects.select_related("patient", "plano_base").get(
            pk=session_note_id
        )
    except SessionNote.DoesNotExist:
        logger.warning(
            "SessionNote %s não encontrado para ajuste pós-sessão", session_note_id
        )
        return None
    patient = note.patient
    llm = get_llm_provider()

    from .prompts import PROMPT_AJUSTE_PLANO

    contexto = pseudonimizar_paciente(patient)
    anamneses = [
        {"versao": a.versao, "tipo": a.tipo, "respostas": a.payload}
        for a in Anamnesis.objects.filter(patient=patient)
        .order_by("-versao")[:3]
    ]
    sessoes = [
        {"data": str(s.data), "evolucao": s.payload}
        for s in patient.sessoes.order_by("-data")[:3]
    ]
    plano_atual = None
    if note.plano_base:
        plano_atual = {
            "versao": note.plano_base.versao,
            "hipoteses": note.plano_base.hipotese,
            "principio": note.plano_base.principio_terapeutico,
            "pontos": note.plano_base.pontos_sugeridos,
            "objetivos": note.plano_base.objetivos,
            "texto": note.plano_base.texto,
        }

    user_prompt = (
        f"Contexto do paciente (pseudonimizado): {json.dumps(contexto, ensure_ascii=False)}\n\n"
        f"Anamneses recentes:\n{json.dumps(anamneses, ensure_ascii=False)}\n\n"
        f"Sessões recentes:\n{json.dumps(sessoes, ensure_ascii=False)}\n\n"
        f"Plano vigente:\n{json.dumps(plano_atual, ensure_ascii=False)}\n\n"
        "Com base na resposta do paciente à sessão mais recente, proponha o plano "
        "para as próximas sessões (manter, ajustar pontos/técnicas, mudar frequência "
        "ou entrar em manutenção)."
    )
    try:
        resultado = llm.completar(PROMPT_AJUSTE_PLANO, user_prompt, json_mode=True)
    except AIProviderError as e:
        registrar_erro(patient, "ajuste_plano", e, provider=llm.name)
        return None
    if "hipoteses" not in resultado and "plano" not in resultado:
        registrar_erro(
            patient, "ajuste_plano",
            "Resposta da IA não veio em JSON válido (possível truncamento)",
            provider=llm.name,
        )
        return None
    run = registrar_ai_run(
        patient, "ajuste_plano", PROMPT_AJUSTE_PLANO, user_prompt, resultado
    )

    ultima_versao = (
        TreatmentPlan.objects.filter(patient=patient).order_by("-versao").first()
    )
    plano = TreatmentPlan.objects.create(
        patient=patient,
        versao=(ultima_versao.versao + 1) if ultima_versao else 1,
        status="proposto",
        hipotese=resultado.get("hipoteses", ""),
        principio_terapeutico=resultado.get("principio_terapeutico", ""),
        pontos_sugeridos=resultado.get("pontos", []),
        objetivos=resultado.get("objetivos", []),
        alertas=resultado.get("alertas", []),
        texto=resultado.get("plano", ""),
        ai_run=run,
    )
    return plano.pk


@_processando("PROC_IA")
def gerar_plano_tratamento(patient_id: int, anamnesis_id: int | None = None):
    """Task: propõe plano de tratamento a partir da anamnese estruturada."""
    from prontuario.models import Anamnesis, TreatmentPlan

    patient = Patient.objects.get(pk=patient_id)
    llm = get_llm_provider()

    from .prompts import PROMPT_PLANO_TRATAMENTO

    contexto = pseudonimizar_paciente(patient)
    historico = []
    for a in Anamnesis.objects.filter(patient=patient).order_by("-versao")[:3]:
        historico.append({"versao": a.versao, "respostas": a.payload})

    user_prompt = (
        f"Contexto do paciente (pseudonimizado): {json.dumps(contexto, ensure_ascii=False)}\n\n"
        f"Anamneses recentes:\n{json.dumps(historico, ensure_ascii=False)}\n\n"
        "Com base na Medicina Tradicional Chinesa, proponha um plano de tratamento inicial."
    )
    try:
        resultado = llm.completar(PROMPT_PLANO_TRATAMENTO, user_prompt, json_mode=True)
    except AIProviderError as e:
        registrar_erro(patient, "plano", e, provider=llm.name)
        return None
    if "hipoteses" not in resultado and "plano" not in resultado:
        registrar_erro(
            patient, "plano",
            "Resposta da IA não veio em JSON válido (possível truncamento)",
            provider=llm.name,
        )
        return None
    run = registrar_ai_run(
        patient, "plano", PROMPT_PLANO_TRATAMENTO, user_prompt, resultado
    )

    ultima_versao = (
        TreatmentPlan.objects.filter(patient=patient).order_by("-versao").first()
    )
    plano = TreatmentPlan.objects.create(
        patient=patient,
        versao=(ultima_versao.versao + 1) if ultima_versao else 1,
        status="proposto",
        hipotese=resultado.get("hipoteses", ""),
        principio_terapeutico=resultado.get("principio_terapeutico", ""),
        pontos_sugeridos=resultado.get("pontos", []),
        objetivos=resultado.get("objetivos", []),
        alertas=resultado.get("alertas", []),
        texto=resultado.get("plano", ""),
        ai_run=run,
    )
    return plano.pk


@_processando("PROC_IA")
def gerar_ajuste_plano_manual(plano_id: int, instrucoes: str):
    """Task: reescreve um plano conforme instruções livres do profissional.

    Cria um novo TreatmentPlan com versao+1 (status proposto), mantendo o
    plano original intacto para comparação.
    """
    from prontuario.models import Anamnesis, TreatmentPlan

    plano = TreatmentPlan.objects.select_related("patient").get(pk=plano_id)
    patient = plano.patient
    llm = get_llm_provider()

    from .prompts import PROMPT_AJUSTE_PLANO_LIVRE

    contexto = pseudonimizar_paciente(patient)
    plano_atual = {
        "hipoteses": plano.hipotese,
        "principio_terapeutico": plano.principio_terapeutico,
        "pontos": plano.pontos_sugeridos,
        "objetivos": plano.objetivos,
        "alertas": plano.alertas,
        "plano": plano.texto,
    }
    anamneses = [
        {"versao": a.versao, "respostas": a.payload}
        for a in Anamnesis.objects.filter(patient=patient).order_by("-versao")[:2]
    ]
    sessoes = [
        {"data": str(s.data), "evolucao": s.payload, "eva_dor": s.eva_dor}
        for s in patient.sessoes.order_by("-data")[:3]
    ]

    user_prompt = (
        f"Contexto do paciente (pseudonimizado): {json.dumps(contexto, ensure_ascii=False)}\n\n"
        f"Anamneses recentes:\n{json.dumps(anamneses, ensure_ascii=False)}\n\n"
        f"Sessões recentes:\n{json.dumps(sessoes, ensure_ascii=False)}\n\n"
        f"Plano vigente (v{plano.versao}):\n{json.dumps(plano_atual, ensure_ascii=False)}\n\n"
        f"INSTRUÇÕES DO PROFISSIONAL PARA O AJUSTE:\n{instrucoes}\n\n"
        "Reescreva o plano completo incorporando essas instruções."
    )
    try:
        resultado = llm.completar(PROMPT_AJUSTE_PLANO_LIVRE, user_prompt, json_mode=True)
    except AIProviderError as e:
        registrar_erro(patient, "ajuste_plano", e, provider=llm.name)
        return None
    if "hipoteses" not in resultado and "plano" not in resultado:
        registrar_erro(
            patient, "ajuste_plano",
            "Resposta da IA não veio em JSON válido (possível truncamento)",
            provider=llm.name,
        )
        return None
    run = registrar_ai_run(
        patient, "ajuste_plano", PROMPT_AJUSTE_PLANO_LIVRE, user_prompt, resultado
    )

    plano_novo = TreatmentPlan.objects.create(
        patient=patient,
        versao=plano.versao + 1,
        status="proposto",
        hipotese=resultado.get("hipoteses", ""),
        principio_terapeutico=resultado.get("principio_terapeutico", ""),
        pontos_sugeridos=resultado.get("pontos", []),
        objetivos=resultado.get("objetivos", []),
        alertas=resultado.get("alertas", []),
        texto=resultado.get("plano", ""),
        ai_run=run,
    )
    return plano_novo.pk


def _setting_bool(chave, default="0"):
    from core.models import Setting

    return Setting.get(chave, default) == "1"


def _setting_int(chave, default=0):
    from core.models import Setting

    try:
        return int(Setting.get(chave, str(default)) or default)
    except (TypeError, ValueError):
        return default


def _expurgar_audio_se_configurado(anamnesis):
    """Apaga o arquivo de áudio bruto após transcrição bem-sucedida.

    O áudio só é necessário durante o processamento; a transcrição e os
    dados estruturados permanecem. Controlado por AUDIO_APAGAR_APOS_PROCESSAR.
    """
    if not _setting_bool("AUDIO_APAGAR_APOS_PROCESSAR", "1"):
        return
    if not anamnesis.audio:
        return
    try:
        anamnesis.audio.delete(save=False)
        anamnesis.audio = None
        anamnesis.save(update_fields=["audio"])
        logger.info("Áudio expurgado após transcrição — anamnese %s", anamnesis.pk)
    except Exception as e:  # noqa: BLE001
        logger.warning("Falha ao expurgar áudio da anamnese %s: %s", anamnesis.pk, e)


def purgar_audios_antigos(*args, **kwargs):
    """Task agendada: remove áudios brutos com mais de AUDIO_RETENCAO_DIAS dias.

    Só apaga audios de anamneses que já têm transcrição (processados) —
    áudios pendentes de processamento são preservados para retry.
    """
    from datetime import timedelta

    from prontuario.models import Anamnesis

    dias = _setting_int("AUDIO_RETENCAO_DIAS", 7)
    if dias <= 0:
        return 0
    limite = timezone.now() - timedelta(days=dias)
    qs = (
        Anamnesis.objects.exclude(audio__isnull=True)
        .exclude(audio="")
        .exclude(transcricao="")
        .filter(criado_em__lt=limite)
    )
    total = 0
    for anamn in qs.iterator():
        try:
            anamn.audio.delete(save=False)
            anamn.audio = None
            anamn.save(update_fields=["audio"])
            total += 1
        except Exception as e:  # noqa: BLE001
            logger.warning("Falha ao expurgar áudio anamnese %s: %s", anamn.pk, e)
    if total:
        logger.info("Expurgo de áudios: %s arquivo(s) removido(s)", total)
    return total

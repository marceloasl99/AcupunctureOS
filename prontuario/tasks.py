import datetime

from django.utils import timezone

from .models import AtendimentoAberto

INATIVIDADE_HORAS = 2


def atendimento_aberto_de(patient=None):
    """Retorna o atendimento aberto mais recente (de um paciente ou geral)."""
    qs = (
        AtendimentoAberto.objects.filter(status="aberto")
        .select_related("patient", "appointment", "plano_base")
    )
    if patient is not None:
        qs = qs.filter(patient=patient)
    return qs.order_by("-iniciado_em").first()


def atendimentos_abertos():
    return (
        AtendimentoAberto.objects.filter(status="aberto")
        .select_related("patient", "appointment")
        .order_by("iniciado_em")
    )


def abrir_atendimento(patient, appointment=None):
    """Cria o registro de atendimento aberto para o paciente."""
    plano = (
        patient.planos.filter(status="aprovado").order_by("-versao").first()
        or patient.planos.order_by("-versao").first()
    )
    return AtendimentoAberto.objects.create(
        patient=patient,
        appointment=appointment,
        plano_base=plano,
        numero_sessao=patient.sessoes.count() + 1,
    )


def encerrar(sessao, como="manual", session_note=None):
    sessao.status = "encerrado"
    sessao.encerrado_em = timezone.now()
    sessao.encerrado_como = como
    sessao.session_note = session_note
    sessao.save(
        update_fields=[
            "status", "encerrado_em", "encerrado_como", "session_note"
        ]
    )
    return sessao


def encerrar_inativos(*args, **kwargs):
    """Encerra automaticamente atendimentos sem acesso há mais de 2h."""
    limite = timezone.now() - datetime.timedelta(hours=INATIVIDADE_HORAS)
    qs = AtendimentoAberto.objects.filter(
        status="aberto", ultimo_acesso_em__lt=limite
    )
    return qs.update(
        status="encerrado",
        encerrado_em=timezone.now(),
        encerrado_como="auto",
    )

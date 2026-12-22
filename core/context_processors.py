import logging

from django.core.cache import cache
from django.db.models import Max, Sum
from django.utils import timezone

logger = logging.getLogger(__name__)
SIDEBAR_CACHE_TTL = 45


def sidebar_stats(request):
    """Dados leves para os widgets do menu lateral (cache de 45s por usuário)."""
    if not request.user.is_authenticated:
        return {}
    cache_key = f"sidebar_stats_u{request.user.pk}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached
    try:
        from datetime import timedelta

        from agenda.models import Appointment, SessionPackage, atualizar_pacotes_vencidos
        from comunicacao.models import Message
        from financeiro.models import Transaction
        from pacientes.models import Patient

        atualizar_pacotes_vencidos()

        hoje = timezone.localdate()
        inicio_hoje = timezone.make_aware(
            timezone.datetime.combine(hoje, timezone.datetime.min.time())
        )
        fim_hoje = inicio_hoje + timezone.timedelta(days=1)

        consultas_hoje = Appointment.objects.filter(
            inicio__gte=inicio_hoje, inicio__lt=fim_hoje,
            status__in=Appointment.STATUS_ATIVOS,
            is_bloqueio=False,
        ).count()

        a_receber = Transaction.objects.filter(
            tipo="entrada", status="previsto"
        ).aggregate(t=Sum("valor"))["t"] or 0

        # filtra em Python: restantes <= 2 e > 0
        pacotes_acabando = [
            p for p in SessionPackage.objects.filter(status="ativo").select_related("patient")
            if 0 < p.sessoes_restantes <= 2
        ][:4]

        pacotes_vencendo = list(
            SessionPackage.objects.filter(
                status="ativo",
                validade__isnull=False,
                validade__gte=hoje,
                validade__lte=hoje + timedelta(days=15),
            )
            .select_related("patient")
            .order_by("validade")[:4]
        )

        # régua de retorno: pacientes sem consulta futura e sem sessão
        # nos últimos RETORNO_DIAS dias (ou nunca atendidos há X dias)
        from comunicacao import msgs
        from core.models import Setting
        from prontuario.models import SessionNote

        retorno_dias = int(Setting.get("RETORNO_DIAS", "30") or 30)
        limite = hoje - timedelta(days=retorno_dias)
        com_consulta_futura = Appointment.objects.filter(
            status__in=Appointment.STATUS_ATIVOS, inicio__gte=timezone.now(), is_bloqueio=False
        ).exclude(patient__isnull=True).values_list("patient_id", flat=True)
        ultimas = {
            r["patient_id"]: r["u"]
            for r in SessionNote.objects.values("patient_id").annotate(u=Max("data"))
        }
        candidatos = (
            Patient.objects.filter(ativo=True)
            .exclude(pk__in=com_consulta_futura)
            .order_by("nome")
        )
        reativar = []
        for p in candidatos:
            ref = ultimas.get(p.pk)
            if ref is None:
                ref = p.criado_em.date()
            if ref < limite:
                reativar.append({
                    "patient": p,
                    "dias": (hoje - ref).days,
                    "link": msgs.wa_link(p, msgs.render("MSG_RETORNO", patient=p)),
                })
        reativar.sort(key=lambda x: -x["dias"])
        reativar = reativar[:5]

        # estoque: materiais que precisam de reposição
        from estoque.models import Material

        estoque_repor = [
            m for m in Material.objects.filter(ativo=True)
            if m.status in ("comprar_ja", "atencao", "zerado")
        ][:4]

        fila = Message.objects.filter(direction="entrada", status="recebido")
        fila_saida = Message.objects.filter(direction="saida", status="pendente")
        data = {
            "side_estoque": estoque_repor,
            "side_retorno": reativar,
            "side_consultas_hoje": consultas_hoje,
            "side_a_receber": a_receber,
            "side_pacotes": pacotes_acabando,
            "side_pacotes_vencendo": pacotes_vencendo,
            "side_pacientes": Patient.objects.count(),
            "side_msgs": Message.objects.filter(status="pendente").count(),
            "side_msgs_pendentes": fila.count() + fila_saida.count(),
            "side_msgs_urgentes": fila.filter(urgente=True).count(),
        }
        cache.set(cache_key, data, SIDEBAR_CACHE_TTL)
        return data
    except Exception:
        logger.exception("Falha ao calcular sidebar_stats")
        return {}

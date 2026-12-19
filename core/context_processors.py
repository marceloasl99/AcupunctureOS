from django.db.models import Sum
from django.utils import timezone


def sidebar_stats(request):
    """Dados leves para os widgets do menu lateral."""
    if not request.user.is_authenticated:
        return {}
    try:
        from agenda.models import Appointment, SessionPackage
        from comunicacao.models import Message
        from financeiro.models import Transaction
        from pacientes.models import Patient

        hoje = timezone.localdate()
        inicio_hoje = timezone.make_aware(
            timezone.datetime.combine(hoje, timezone.datetime.min.time())
        )
        fim_hoje = inicio_hoje + timezone.timedelta(days=1)

        consultas_hoje = Appointment.objects.filter(
            inicio__gte=inicio_hoje, inicio__lt=fim_hoje,
            status__in=Appointment.STATUS_ATIVOS,
        ).count()

        a_receber = Transaction.objects.filter(
            tipo="entrada", status="previsto"
        ).aggregate(t=Sum("valor"))["t"] or 0

        # filtra em Python: restantes <= 2 e > 0
        pacotes_acabando = [
            p for p in SessionPackage.objects.filter(status="ativo").select_related("patient")
            if 0 < p.sessoes_restantes <= 2
        ][:4]

        return {
            "side_consultas_hoje": consultas_hoje,
            "side_a_receber": a_receber,
            "side_pacotes": pacotes_acabando,
            "side_pacientes": Patient.objects.count(),
            "side_msgs": Message.objects.filter(status="pendente").count(),
        }
    except Exception:
        return {}

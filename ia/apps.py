import logging

from django.apps import AppConfig

logger = logging.getLogger(__name__)


class IaConfig(AppConfig):
    name = "ia"
    verbose_name = "IA"

    def ready(self):
        # Expurgo diário de áudios brutos já processados (retenção configurável)
        try:
            from django_q.models import Schedule
            from django_q.tasks import schedule

            Schedule.objects.filter(name="purgar_audios").delete()
            schedule(
                "ia.services.purgar_audios_antigos",
                schedule_type=Schedule.CRON,
                cron="0 3 * * *",
                name="purgar_audios",
            )
        except Exception as e:  # noqa: BLE001
            # banco pode ainda não existir (migrate inicial)
            logger.debug("Não foi possível agendar expurgo de áudios: %s", e)

from django.apps import AppConfig


class ProntuarioConfig(AppConfig):
    name = "prontuario"
    verbose_name = "Prontuário"

    def ready(self):
        # Verifica a cada 15 min se há atendimento aberto sem acesso há 2h+
        try:
            from django_q.models import Schedule
            from django_q.tasks import schedule

            Schedule.objects.filter(name="encerrar_atendimentos").delete()
            schedule(
                "prontuario.tasks.encerrar_inativos",
                schedule_type=Schedule.MINUTES,
                minutes=15,
                name="encerrar_atendimentos",
            )
        except Exception:  # noqa: BLE001
            pass  # banco pode ainda não existir (migrate inicial)

from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = "core"
    verbose_name = "Núcleo"

    def ready(self):
        # Ao subir o worker, zera contadores de processamento (evita indicador
        # preso se o worker morreu no meio de uma task)
        import sys

        if "qcluster" in sys.argv:
            from .backup import sincronizar_agendamento
            from .processamento import zerar_tudo

            zerar_tudo()
            try:
                sincronizar_agendamento()
            except Exception:
                pass

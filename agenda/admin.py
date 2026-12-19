from django.contrib import admin

from .models import Appointment, SessionPackage


@admin.register(SessionPackage)
class SessionPackageAdmin(admin.ModelAdmin):
    list_display = ("patient", "total_sessoes", "sessoes_usadas", "valor_total", "status")
    list_filter = ("status",)
    search_fields = ("patient__nome",)


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("paciente_nome", "inicio", "fim", "status")
    list_filter = ("status", "inicio")
    search_fields = ("patient__nome", "nome_paciente_livre")
    date_hierarchy = "inicio"

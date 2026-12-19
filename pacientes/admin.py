from django.contrib import admin

from .models import Consent, Patient


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ("nome", "telefone", "ativo", "criado_em")
    search_fields = ("nome", "telefone")
    list_filter = ("ativo", "sexo")


@admin.register(Consent)
class ConsentAdmin(admin.ModelAdmin):
    list_display = ("patient", "tipo", "aceito_em", "revogado_em")
    list_filter = ("tipo",)

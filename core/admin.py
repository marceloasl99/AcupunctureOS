from django.contrib import admin

from .models import Setting


@admin.register(Setting)
class SettingAdmin(admin.ModelAdmin):
    list_display = ("chave", "descricao", "sensivel", "atualizado_em")
    search_fields = ("chave",)

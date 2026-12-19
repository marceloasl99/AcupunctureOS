from django.contrib import admin

from .models import Message


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("patient", "tipo", "canal", "status", "criado_em")
    list_filter = ("status", "tipo", "canal")
    search_fields = ("patient__nome", "corpo")

from django.contrib import admin

from .models import Transaction


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("data", "tipo", "descricao", "valor", "status", "patient")
    list_filter = ("tipo", "status", "categoria", "metodo")
    search_fields = ("descricao", "patient__nome")

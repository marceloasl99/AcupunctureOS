from django.contrib import admin

from .models import DocumentoFiscal


@admin.register(DocumentoFiscal)
class DocumentoFiscalAdmin(admin.ModelAdmin):
    list_display = ("tipo", "numero", "patient", "valor_servico", "status", "criado_em")
    list_filter = ("tipo", "status")
    search_fields = ("numero", "patient__nome")

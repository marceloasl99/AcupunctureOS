from django.contrib import admin

from .models import Material, Movimentacao


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ["nome", "unidade", "estoque_atual", "consumo_semanal", "ativo"]
    list_filter = ["ativo"]
    search_fields = ["nome", "fornecedor"]


@admin.register(Movimentacao)
class MovimentacaoAdmin(admin.ModelAdmin):
    list_display = ["material", "tipo", "quantidade", "data", "motivo"]
    list_filter = ["tipo", "data"]

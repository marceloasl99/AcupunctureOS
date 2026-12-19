from django.contrib import admin

from .models import CustoFixo, Material, Movimentacao


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ["nome", "categoria", "unidade", "estoque_atual", "consumo_semanal", "ativo"]
    list_filter = ["ativo", "categoria"]
    search_fields = ["nome", "fornecedor"]


@admin.register(Movimentacao)
class MovimentacaoAdmin(admin.ModelAdmin):
    list_display = ["material", "tipo", "quantidade", "data", "motivo"]
    list_filter = ["tipo", "data"]


@admin.register(CustoFixo)
class CustoFixoAdmin(admin.ModelAdmin):
    list_display = ["nome", "tipo", "valor", "ativo"]
    list_filter = ["tipo", "ativo"]

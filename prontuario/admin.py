from django.contrib import admin

from .models import AIRun, Anamnesis, SessionNote, TreatmentPlan


class AnamnesisInline(admin.TabularInline):
    model = Anamnesis
    extra = 0
    readonly_fields = ("versao", "status", "criado_em", "assinado_em")


class SessionNoteInline(admin.TabularInline):
    model = SessionNote
    extra = 0
    readonly_fields = ("data", "status", "criado_em")


@admin.register(Anamnesis)
class AnamnesisAdmin(admin.ModelAdmin):
    list_display = ("patient", "versao", "status", "criado_em")
    list_filter = ("status",)
    search_fields = ("patient__nome",)


@admin.register(SessionNote)
class SessionNoteAdmin(admin.ModelAdmin):
    list_display = ("patient", "data", "status")
    list_filter = ("status", "data")
    search_fields = ("patient__nome",)


@admin.register(TreatmentPlan)
class TreatmentPlanAdmin(admin.ModelAdmin):
    list_display = ("patient", "versao", "status", "criado_em", "aprovado_em")
    list_filter = ("status",)
    search_fields = ("patient__nome",)


@admin.register(AIRun)
class AIRunAdmin(admin.ModelAdmin):
    list_display = ("patient", "finalidade", "modelo", "status", "criado_em", "decisao")
    list_filter = ("finalidade", "status", "decisao")
    search_fields = ("patient__nome",)
    readonly_fields = ("prompt_hash", "tokens_entrada", "tokens_saida", "input_resumo", "output")

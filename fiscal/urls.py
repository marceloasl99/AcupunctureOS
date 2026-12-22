from django.urls import path

from . import views

urlpatterns = [
    path("", views.fiscal_dashboard, name="fiscal_dashboard"),
    path("contabil/", views.contabil, name="fiscal_contabil"),
    path("contabil/csv/", views.contabil_csv, name="fiscal_contabil_csv"),
    path("contabil/pacote-contador/", views.fiscal_pacote_contador, name="fiscal_pacote_contador"),
    path("reconta/<int:pk>/", views.reconta, name="fiscal_reconta"),
    path("config/", views.fiscal_config, name="fiscal_config"),
    path("emitir/", views.doc_emitir, name="doc_emitir"),
    path("<int:pk>/pdf/", views.doc_download, name="doc_download"),
    path("<int:pk>/email/", views.doc_email, name="doc_email"),
    path("<int:pk>/emitida/", views.doc_marcar_emitida, name="doc_marcar_emitida"),
    path("<int:pk>/cancelar/", views.doc_cancelar, name="doc_cancelar"),
    path("<int:pk>/confirmar-cancelamento/", views.doc_confirmar_cancelamento,
         name="doc_confirmar_cancelamento"),
    path("<int:pk>/simular-dps/", views.nfse_simular_dps, name="nfse_simular_dps"),
]

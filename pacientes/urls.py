from django.urls import path

from . import views

urlpatterns = [
    path("", views.patient_list, name="patient_list"),
    path("novo/", views.patient_create, name="patient_create"),
    path("<int:pk>/", views.patient_detail, name="patient_detail"),
    path("<int:pk>/editar/", views.patient_edit, name="patient_edit"),
    path("<int:pk>/pacote/", views.patient_package, name="patient_package"),
    path("<int:pk>/lancar/", views.patient_lancar, name="patient_lancar"),
    path("<int:pk>/custo/", views.patient_custo, name="patient_custo"),
    path("<int:pk>/cobranca/<int:note_pk>/", views.patient_cobranca, name="patient_cobranca"),
    path("<int:pk>/exportar-lgpd/", views.patient_export_lgpd, name="patient_export_lgpd"),
    path("<int:pk>/anexos/novo/", views.patient_anexo_upload, name="patient_anexo_upload"),
    path("<int:pk>/anexos/<int:anexo_pk>/baixar/", views.patient_anexo_download, name="patient_anexo_download"),
    path("<int:pk>/anexos/<int:anexo_pk>/excluir/", views.patient_anexo_delete, name="patient_anexo_delete"),
]

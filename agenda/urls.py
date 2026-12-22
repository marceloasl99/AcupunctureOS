from django.urls import path

from . import views

urlpatterns = [
    path("", views.agenda, name="agenda"),
    path("novo/", views.appointment_create, name="appointment_create"),
    path("<int:pk>/editar/", views.appointment_edit, name="appointment_edit"),
    path("<int:pk>/status/", views.appointment_status, name="appointment_status"),
    path("<int:pk>/custo/", views.appointment_custo, name="appointment_custo"),
    path("<int:pk>/cancelar-serie/", views.cancelar_serie, name="appointment_cancelar_serie"),
    path("lista-espera/", views.lista_espera_view, name="agenda_lista_espera"),
    path("bloqueio/", views.agenda_bloqueio, name="agenda_bloqueio"),
    path("lista-espera/<int:pk>/status/", views.lista_espera_status, name="agenda_lista_espera_status"),
    path("pacotes/novo/<int:patient_id>/", views.package_create, name="package_create"),
    path("api/paciente/<int:pk>/resumo/", views.patient_summary_api, name="patient_summary_api"),
]

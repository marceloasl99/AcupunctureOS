from django.urls import path

from . import views

urlpatterns = [
    path("", views.agenda, name="agenda"),
    path("novo/", views.appointment_create, name="appointment_create"),
    path("<int:pk>/editar/", views.appointment_edit, name="appointment_edit"),
    path("<int:pk>/status/", views.appointment_status, name="appointment_status"),
    path("<int:pk>/custo/", views.appointment_custo, name="appointment_custo"),
    path("pacotes/novo/<int:patient_id>/", views.package_create, name="package_create"),
    path("api/paciente/<int:pk>/resumo/", views.patient_summary_api, name="patient_summary_api"),
]

from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("ajustes/", views.ajustes, name="ajustes"),
    path("ajuda/", views.ajuda, name="ajuda"),
    path("status-processamento/", views.processamento_status, name="processamento_status"),
]

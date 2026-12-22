from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("ajustes/", views.ajustes, name="ajustes"),
    path("ajuda/", views.ajuda, name="ajuda"),
    path("backup/gerar/", views.backup_gerar, name="backup_gerar"),
    path("backup/<int:pk>/download/", views.backup_download, name="backup_download"),
    path("backup/<int:pk>/restaurar/", views.backup_restaurar, name="backup_restaurar"),
    path("backup/<int:pk>/excluir/", views.backup_excluir, name="backup_excluir"),
    path("backup/limpar-antigos/", views.backup_limpar_antigos, name="backup_limpar_antigos"),
    path("seguranca/", views.seguranca_2fa, name="seguranca_2fa"),
    path("2fa/verificar/", views.verificar_2fa, name="verificar_2fa"),
    path("busca-rapida/", views.busca_rapida, name="busca_rapida"),
    path("robots.txt", views.robots_txt, name="robots_txt"),
    path("status-processamento/", views.processamento_status, name="processamento_status"),
]

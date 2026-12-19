from django.urls import path

from . import views

urlpatterns = [
    path("", views.estoque_list, name="estoque_list"),
    path("custos/", views.custos, name="custos"),
    path("novo/", views.material_create, name="material_create"),
    path("<int:pk>/editar/", views.material_edit, name="material_edit"),
    path("movimentacao/", views.movimentacao_create, name="movimentacao_create"),
]

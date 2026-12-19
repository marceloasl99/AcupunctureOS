from django.urls import path

from . import views

urlpatterns = [
    path("", views.financeiro_dashboard, name="financeiro_dashboard"),
    path("transacoes/", views.transaction_list, name="transaction_list"),
    path("transacoes/nova/", views.transaction_create, name="transaction_create"),
    path("transacoes/<int:pk>/editar/", views.transaction_edit, name="transaction_edit"),
    path("transacoes/<int:pk>/excluir/", views.transaction_delete, name="transaction_delete"),
    path("imposto/", views.settings_financeiro, name="financeiro_imposto"),
]

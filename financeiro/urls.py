from django.urls import path

from . import views

urlpatterns = [
    path("", views.financeiro_dashboard, name="financeiro_dashboard"),
    path("transacoes/", views.transaction_list, name="transaction_list"),
    path("transacoes/nova/", views.transaction_create, name="transaction_create"),
    path("transacoes/<int:pk>/editar/", views.transaction_edit, name="transaction_edit"),
    path("transacoes/<int:pk>/excluir/", views.transaction_delete, name="transaction_delete"),
    path("custos-fixos/", views.custos_fixos, name="financeiro_custos_fixos"),
    path("insumos/", views.insumos, name="financeiro_insumos"),
    path("planos/", views.planos, name="financeiro_planos"),
    path("imposto/", views.settings_financeiro, name="financeiro_imposto"),
    path("indicadores/", views.bi_dashboard, name="financeiro_bi"),
    path("cobranca/<int:pk>/", views.cobranca_link, name="cobranca_link"),
    path("webhook/<str:gateway>/", views.webhook_pagamento, name="financeiro_webhook"),
]

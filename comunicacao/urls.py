from django.urls import path

from . import views

urlpatterns = [
    path("", views.message_list, name="message_list"),
    path("nova/", views.message_create, name="message_create"),
    path("<int:pk>/enviada/", views.message_mark_sent, name="message_mark_sent"),
    path("webhook/", views.webhook_whatsapp, name="whatsapp_webhook"),
]

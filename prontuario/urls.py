from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="prontuario_index"),
    path("paciente/<int:patient_pk>/anamnese/", views.anamnesis_list, name="anamnesis_list"),
    path("paciente/<int:patient_pk>/anamnese/nova/", views.anamnesis_create, name="anamnesis_create"),
    path("paciente/<int:patient_pk>/sessao/nova/", views.session_create, name="session_create"),
    path("atendimento/iniciar/", views.atendimento_iniciar, name="atendimento_iniciar"),
    path("atendimento/aberto/<int:pk>/ping/", views.atendimento_ping, name="atendimento_ping"),
    path("atendimento/aberto/<int:pk>/encerrar/", views.atendimento_encerrar, name="atendimento_encerrar"),
    path("paciente/<int:patient_pk>/atender/", views.atendimento, name="atendimento"),
    path("paciente/<int:patient_pk>/plano/gerar/", views.plan_generate, name="plan_generate"),
    path("anamnese/<int:pk>/", views.anamnesis_detail, name="anamnesis_detail"),
    path("anamnese/<int:pk>/roteiro/", views.anamnesis_wizard, name="anamnesis_wizard"),
    path("anamnese/<int:pk>/reprocessar/", views.anamnesis_reprocess, name="anamnesis_reprocess"),
    path("anamnese/<int:pk>/transcricao/", views.anamnesis_transcricao_save, name="anamnesis_transcricao_save"),
    path("anamnese/<int:pk>/assinar/", views.anamnesis_sign, name="anamnesis_sign"),
    path("sessao/<int:pk>/editar/", views.session_edit, name="session_edit"),
    path("sessao/<int:pk>/assinar/", views.session_sign, name="session_sign"),
    path("sessao/<int:pk>/orientacoes-pdf/", views.session_orientacoes_pdf, name="session_orientacoes_pdf"),
    path("sessao/<int:pk>/declaracao-pdf/", views.session_declaracao_pdf, name="session_declaracao_pdf"),
    path("paciente/<int:patient_pk>/prontuario-pdf/", views.patient_prontuario_pdf, name="patient_prontuario_pdf"),
    path("paciente/<int:patient_pk>/pre-anamnese/gerar/", views.pre_anamnese_gerar, name="pre_anamnese_gerar"),
    path("pre/<str:token>/", views.pre_anamnese_form, name="pre_anamnese_form"),
    path("transcrever-audio/", views.transcrever_audio_rapido, name="transcrever_audio_rapido"),
    path("protocolos/", views.protocolo_list, name="protocolo_list"),
    path("plano/<int:pk>/", views.plan_detail, name="plan_detail"),
    path("plano/<int:pk>/aprovar/", views.plan_approve, name="plan_approve"),
    path("plano/<int:pk>/ajustar/", views.plan_ajustar, name="plan_ajustar"),
]

from django.conf import settings
from django.db import models
from django.utils import timezone

from core.crypto import EncryptedJSONField, EncryptedTextField
from pacientes.models import Patient


class Anamnesis(models.Model):
    STATUS_CHOICES = [
        ("rascunho", "Rascunho"),
        ("revisada", "Revisada"),
        ("assinada", "Assinada"),
    ]

    TIPO_CHOICES = [
        ("inicial", "Inicial"),
        ("retorno", "Retorno / mini-anamnese"),
    ]

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="anamneses")
    appointment = models.ForeignKey(
        "agenda.Appointment",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="anamneses",
    )
    tipo = models.CharField("tipo", max_length=10, choices=TIPO_CHOICES, default="inicial")
    versao = models.PositiveIntegerField("versão", default=1)
    payload = EncryptedJSONField("respostas", default=dict, blank=True)
    transcricao = EncryptedTextField("transcrição do áudio", blank=True)
    audio = models.FileField("áudio original", upload_to="audios/%Y/%m/", null=True, blank=True)
    status = models.CharField("status", max_length=20, choices=STATUS_CHOICES, default="rascunho")
    criado_em = models.DateTimeField("criado em", default=timezone.now)
    atualizado_em = models.DateTimeField("atualizado em", auto_now=True)
    assinado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="anamneses_assinadas",
    )
    assinado_em = models.DateTimeField("assinado em", null=True, blank=True)

    class Meta:
        ordering = ["-versao", "-criado_em"]
        verbose_name = "anamnese"
        verbose_name_plural = "anamneses"
        unique_together = ["patient", "versao"]

    def __str__(self):
        return f"Anamnese v{self.versao} — {self.patient}"


class SessionNote(models.Model):
    STATUS_CHOICES = [
        ("rascunho", "Rascunho"),
        ("assinada", "Assinada"),
    ]

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="sessoes")
    appointment = models.ForeignKey(
        "agenda.Appointment",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="notas",
    )
    data = models.DateField("data", default=timezone.localdate)
    eva_dor = models.PositiveSmallIntegerField(
        "EVA — dor atual (0-10)", null=True, blank=True,
        help_text="Escala visual analógica da dor relatada pelo paciente",
    )
    payload = EncryptedJSONField("evolução", default=dict, blank=True)
    ai_sugestao = EncryptedJSONField("sugestão da IA", null=True, blank=True)
    plano_base = models.ForeignKey(
        "TreatmentPlan",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sessoes_baseadas",
        verbose_name="plano de referência",
    )
    seguiu_plano = models.BooleanField(
        "seguiu o plano", null=True, blank=True,
        help_text="True = executou como proposto; False = desviou/improvisou",
    )
    justificativa_desvio = EncryptedTextField(
        "justificativa do desvio", blank=True,
        help_text="Obrigatória quando o tratamento realizado difere do plano",
    )
    status = models.CharField("status", max_length=20, choices=STATUS_CHOICES, default="rascunho")
    cobranca_pendente = models.BooleanField(
        "cobrança pendente",
        default=False,
        help_text="Atendimento salvo sem dados financeiros — aguarda baixa do profissional",
    )
    criado_em = models.DateTimeField("criado em", default=timezone.now)
    assinado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    assinado_em = models.DateTimeField("assinado em", null=True, blank=True)

    class Meta:
        ordering = ["-data", "-criado_em"]
        verbose_name = "evolução de sessão"
        verbose_name_plural = "evoluções de sessão"

    def __str__(self):
        return f"Sessão {self.data:%d/%m/%Y} — {self.patient}"


class TreatmentPlan(models.Model):
    STATUS_CHOICES = [
        ("proposto", "Proposto pela IA"),
        ("em_revisao", "Em revisão"),
        ("aprovado", "Aprovado"),
        ("arquivado", "Arquivado"),
    ]

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="planos")
    versao = models.PositiveIntegerField("versão", default=1)
    status = models.CharField("status", max_length=20, choices=STATUS_CHOICES, default="proposto")
    hipotese = EncryptedTextField("hipótese(s) de padrão", blank=True)
    principio_terapeutico = EncryptedTextField("princípio terapêutico", blank=True)
    pontos_sugeridos = EncryptedJSONField("pontos e técnicas", default=list, blank=True)
    objetivos = EncryptedJSONField("objetivos", default=list, blank=True)
    alertas = EncryptedJSONField("alertas/contraindicações", default=list, blank=True)
    texto = EncryptedTextField("plano de tratamento", blank=True)
    ai_run = models.ForeignKey(
        "AIRun", on_delete=models.SET_NULL, null=True, blank=True, related_name="planos"
    )
    criado_em = models.DateTimeField("criado em", default=timezone.now)
    atualizado_em = models.DateTimeField("atualizado em", auto_now=True)
    aprovado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="planos_aprovados",
    )
    aprovado_em = models.DateTimeField("aprovado em", null=True, blank=True)

    class Meta:
        ordering = ["-versao", "-criado_em"]
        verbose_name = "plano de tratamento"
        verbose_name_plural = "planos de tratamento"
        unique_together = ["patient", "versao"]

    def __str__(self):
        return f"Plano v{self.versao} — {self.patient}"


class AIRun(models.Model):
    FINALIDADE_CHOICES = [
        ("transcricao", "Transcrição de áudio"),
        ("resumo_anamnese", "Resumo/estruturação da anamnese"),
        ("classificacao", "Classificação de padrões"),
        ("plano", "Proposta de plano de tratamento"),
        ("comparacao", "Comparação entre sessões"),
        ("ajuste_plano", "Ajuste de plano pós-sessão"),
    ]
    STATUS_CHOICES = [
        ("pendente", "Pendente"),
        ("concluido", "Concluído"),
        ("erro", "Erro"),
    ]

    patient = models.ForeignKey(
        Patient, on_delete=models.SET_NULL, null=True, blank=True, related_name="ai_runs"
    )
    finalidade = models.CharField("finalidade", max_length=30, choices=FINALIDADE_CHOICES)
    modelo = models.CharField("modelo", max_length=100, blank=True)
    provider = models.CharField("provedor", max_length=30, blank=True)
    prompt_hash = models.CharField("hash do prompt", max_length=64, blank=True)
    tokens_entrada = models.IntegerField("tokens de entrada", default=0)
    tokens_saida = models.IntegerField("tokens de saída", default=0)
    input_resumo = models.TextField("resumo do input (sem dados sensíveis)", blank=True)
    output = EncryptedJSONField("saída", default=dict, blank=True)
    status = models.CharField("status", max_length=20, choices=STATUS_CHOICES, default="pendente")
    erro = models.TextField("erro", blank=True)
    criado_em = models.DateTimeField("criado em", default=timezone.now)
    concluido_em = models.DateTimeField("concluído em", null=True, blank=True)
    revisado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ai_runs_revisados",
    )
    revisado_em = models.DateTimeField("revisado em", null=True, blank=True)
    decisao = models.CharField(
        "decisão do profissional",
        max_length=20,
        blank=True,
        choices=[("aceito", "Aceito"), ("editado", "Editado"), ("rejeitado", "Rejeitado")],
    )

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "execução de IA"
        verbose_name_plural = "execuções de IA"

    def __str__(self):
        return f"{self.get_finalidade_display()} — {self.patient or '—'} ({self.status})"


class AtendimentoAberto(models.Model):
    """Sessão de atendimento iniciada manualmente, ainda não concluída.

    Aberta ao clicar em "Iniciar atendimento"; fechada ao salvar a evolução
    (SessionNote), ao descartar manualmente ou automaticamente após 2h sem
    atividade na tela.
    """

    STATUS_CHOICES = [
        ("aberto", "Aberto"),
        ("encerrado", "Encerrado"),
    ]
    ENCERRAMENTO_CHOICES = [
        ("salvo", "Salvo com registro (SessionNote)"),
        ("manual", "Encerrado manualmente sem registro"),
        ("auto", "Encerrado automaticamente por inatividade"),
    ]

    patient = models.ForeignKey(
        Patient, on_delete=models.CASCADE, related_name="atendimentos_abertos"
    )
    appointment = models.ForeignKey(
        "agenda.Appointment",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="atendimentos_abertos",
    )
    plano_base = models.ForeignKey(
        "TreatmentPlan",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    session_note = models.ForeignKey(
        "SessionNote",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="atendimento_aberto",
    )
    numero_sessao = models.PositiveIntegerField("nº da sessão", default=1)
    pontos_rascunho = EncryptedJSONField(
        "pontos aplicados (rascunho/confirmados)", default=dict, blank=True
    )
    rascunho = EncryptedJSONField(
        "rascunho completo do atendimento", default=dict, blank=True
    )
    status = models.CharField("status", max_length=10, choices=STATUS_CHOICES, default="aberto")
    iniciado_em = models.DateTimeField("iniciado em", default=timezone.now)
    ultimo_acesso_em = models.DateTimeField("último acesso", default=timezone.now)
    encerrado_em = models.DateTimeField("encerrado em", null=True, blank=True)
    encerrado_como = models.CharField(
        "encerrado como", max_length=10, choices=ENCERRAMENTO_CHOICES, blank=True
    )

    class Meta:
        ordering = ["-iniciado_em"]
        verbose_name = "atendimento aberto"
        verbose_name_plural = "atendimentos abertos"

    def __str__(self):
        return f"Atendimento aberto — {self.patient} (sessão {self.numero_sessao})"


class Protocolo(models.Model):
    """Biblioteca pessoal de protocolos e combinações de pontos (MTC)."""

    nome = models.CharField("nome do protocolo", max_length=120)
    indicacao = models.CharField("indicação / queixa", max_length=200, blank=True)
    pontos = models.TextField("pontos (separados por vírgula)", help_text="Ex.: VG20, Yintang, C7, CS6, BP6")
    tecnicas = models.CharField("técnicas", max_length=200, blank=True, help_text="Ex.: moxa, ventosa, auriculoterapia")
    observacoes = models.TextField("observações / recomendações", blank=True)
    ativo = models.BooleanField("ativo", default=True)
    criado_em = models.DateTimeField("criado em", default=timezone.now)

    class Meta:
        ordering = ["nome"]
        verbose_name = "protocolo MTC"
        verbose_name_plural = "protocolos MTC"

    def __str__(self):
        return self.nome

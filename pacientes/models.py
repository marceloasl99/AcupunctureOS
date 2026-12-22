from django.db import models
from django.utils import timezone

from core.crypto import EncryptedCharField, EncryptedTextField, idx_telefone


class Patient(models.Model):
    SEXO_CHOICES = [
        ("F", "Feminino"),
        ("M", "Masculino"),
        ("O", "Outro"),
        ("N", "Prefere não informar"),
    ]

    nome = models.CharField("nome", max_length=200)
    telefone = EncryptedCharField("telefone (WhatsApp)", blank=True)
    telefone_idx = models.CharField(
        "índice cego do telefone", max_length=64, db_index=True,
        null=True, blank=True,
    )
    email = EncryptedCharField("e-mail", blank=True)
    nascimento = models.DateField("data de nascimento", null=True, blank=True)
    sexo = models.CharField("sexo", max_length=1, choices=SEXO_CHOICES, blank=True)

    # Dados para nota fiscal (criptografados — decriptados na hora de emitir)
    documento = EncryptedCharField(
        "CPF/CNPJ", blank=True, help_text="Somente números"
    )
    nome_fiscal = EncryptedCharField(
        "nome completo / razão social (NF)", blank=True
    )
    cep = EncryptedCharField("CEP", blank=True)
    endereco = EncryptedCharField("logradouro", blank=True)
    numero = EncryptedCharField("número", blank=True)
    complemento = EncryptedCharField("complemento", blank=True)
    bairro = EncryptedCharField("bairro", blank=True)
    cidade = EncryptedCharField("cidade", blank=True)
    uf = EncryptedCharField("UF", blank=True)

    GESTANTE_CHOICES = [
        ("", "Não informado"),
        ("nao", "Não"),
        ("sim", "Sim"),
        ("nao_sei", "Não sabe"),
    ]

    # Checklist de segurança para acupuntura
    gestante = models.CharField(
        "gestante", max_length=10, choices=GESTANTE_CHOICES, blank=True
    )
    usa_anticoagulante = models.BooleanField("usa anticoagulante", default=False)
    tem_marcapasso = models.BooleanField("marcapasso", default=False)
    alertas_saude = EncryptedTextField(
        "outros alertas de saúde",
        blank=True,
        help_text="Ex.: alergia a materiais, infecção de pele, cirurgias recentes",
    )

    cobranca_customer_id = models.CharField(
        "id do cliente no gateway de cobrança", max_length=64, blank=True
    )
    custo_sessao_manual = models.DecimalField(
        "custo por sessão (R$)",
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Deixe vazio para usar a estimativa automática (insumos + rateio de fixos)",
    )

    observacoes = EncryptedTextField("observações", blank=True)
    tags = models.CharField("tags", max_length=300, blank=True, help_text="Separadas por vírgula")
    ativo = models.BooleanField("ativo", default=True)
    criado_em = models.DateTimeField("criado em", default=timezone.now)

    class Meta:
        ordering = ["nome"]
        verbose_name = "paciente"
        verbose_name_plural = "pacientes"

    def __str__(self):
        return f"{self.codigo} — {self.nome}" if self.pk else self.nome

    @property
    def codigo(self):
        """ID legível e único exibido na interface (PAC-0001)."""
        return f"PAC-{self.pk:04d}" if self.pk else "PAC-????"

    def save(self, *args, **kwargs):
        self.telefone_idx = idx_telefone(self.telefone) or None
        super().save(*args, **kwargs)

    @property
    def idade(self):
        if not self.nascimento:
            return None
        hoje = timezone.localdate()
        return hoje.year - self.nascimento.year - (
            (hoje.month, hoje.day) < (self.nascimento.month, self.nascimento.day)
        )

    @property
    def endereco_completo(self):
        partes = [
            self.endereco,
            f"nº {self.numero}" if self.numero else "",
            self.complemento,
            self.bairro,
            f"{self.cidade}/{self.uf}" if self.cidade and self.uf else self.cidade or self.uf,
            f"CEP {self.cep}" if self.cep else "",
        ]
        return ", ".join(p for p in partes if p)

    @property
    def alertas_seguranca(self):
        """Lista de alertas de segurança para exibir antes/durante o atendimento."""
        alertas = []
        if self.gestante == "sim":
            alertas.append("Gestante — avaliar pontos proibidos na gestação")
        elif self.gestante == "nao_sei":
            alertas.append("Gestação não confirmada — perguntar antes de aplicar")
        if self.usa_anticoagulante:
            alertas.append("Uso de anticoagulante — evitar pontos que sangram muito")
        if self.tem_marcapasso:
            alertas.append("Marcapasso — contraindica eletroacupuntura")
        if self.alertas_saude.strip():
            alertas.append(self.alertas_saude.strip())
        return alertas

    @property
    def telefone_e164(self):
        digits = "".join(c for c in self.telefone if c.isdigit())
        if digits.startswith("55"):
            return f"+{digits}"
        if digits.startswith("0"):
            digits = digits[1:]
        return f"+55{digits}"


class Consent(models.Model):
    TIPO_CHOICES = [
        ("lgpd_dados", "LGPD — dados pessoais"),
        ("lgpd_saude", "LGPD — dados de saúde (sensíveis)"),
        ("marketing", "Contato/marketing pelo WhatsApp"),
        ("foto_lingua", "Fotografia da língua"),
        ("audio_ia", "Áudio para transcrição por IA"),
    ]

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="consents")
    tipo = models.CharField("tipo", max_length=20, choices=TIPO_CHOICES)
    versao_texto = models.CharField("versão do texto", max_length=50)
    aceito_em = models.DateTimeField("aceito em", default=timezone.now)
    ip = models.GenericIPAddressField("IP", null=True, blank=True)
    user_agent = models.CharField("user agent", max_length=300, blank=True)
    revogado_em = models.DateTimeField("revogado em", null=True, blank=True)

    class Meta:
        verbose_name = "consentimento"
        verbose_name_plural = "consentimentos"
        ordering = ["-aceito_em"]

    def __str__(self):
        return f"{self.patient} — {self.get_tipo_display()}"

    @property
    def vigente(self):
        return self.revogado_em is None


class AnexoClinico(models.Model):
    """Arquivo clínico criptografado em disco (foto da língua, pulso, exames)."""

    TIPO_CHOICES = [
        ("foto_lingua", "Foto da língua"),
        ("foto_pulso", "Foto / registro complementar"),
        ("exame", "Exame (PDF / imagem)"),
        ("outro", "Outro anexo"),
    ]

    patient = models.ForeignKey(
        Patient, on_delete=models.CASCADE, related_name="anexos"
    )
    tipo = models.CharField("tipo", max_length=20, choices=TIPO_CHOICES, default="exame")
    titulo = EncryptedCharField("título / descrição", blank=True)
    nome_original = EncryptedCharField("nome original do arquivo", blank=True)
    content_type = models.CharField("content-type", max_length=120, default="application/octet-stream")
    tamanho_bytes = models.PositiveIntegerField("tamanho (bytes)", default=0)
    arquivo_cifrado = models.CharField("caminho relativo cifrado", max_length=255)
    consentimento_ok = models.BooleanField("consentimento verificado", default=True)
    criado_em = models.DateTimeField("criado em", default=timezone.now)

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "anexo clínico"
        verbose_name_plural = "anexos clínicos"

    def __str__(self):
        return f"{self.get_tipo_display()} — {self.patient}"

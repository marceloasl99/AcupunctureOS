from django.db import models


class Setting(models.Model):
    chave = models.CharField("chave", max_length=100, unique=True)
    valor = models.TextField("valor", blank=True)
    descricao = models.CharField("descrição", max_length=200, blank=True)
    sensivel = models.BooleanField("sensível", default=False)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["chave"]
        verbose_name = "configuração"
        verbose_name_plural = "configurações"

    def __str__(self):
        return self.chave

    @classmethod
    def get(cls, chave, default=""):
        try:
            return cls.objects.get(chave=chave).valor or default
        except cls.DoesNotExist:
            return default

    @classmethod
    def set(cls, chave, valor, descricao="", sensivel=False):
        obj, _ = cls.objects.update_or_create(
            chave=chave,
            defaults={"valor": valor, "descricao": descricao, "sensivel": sensivel},
        )
        return obj


class BackupRun(models.Model):
    STATUS_CHOICES = [
        ("rodando", "Em andamento"),
        ("concluido", "Concluído"),
        ("erro", "Erro"),
    ]
    TIPO_CHOICES = [
        ("backup", "Backup"),
        ("restauracao", "Restauração"),
    ]

    tipo = models.CharField("tipo", max_length=12, choices=TIPO_CHOICES, default="backup")
    modo = models.CharField("modo", max_length=10, blank=True)  # completo | simples
    status = models.CharField("status", max_length=12, choices=STATUS_CHOICES, default="rodando")
    arquivo = models.CharField("arquivo", max_length=255, blank=True)
    tamanho_mb = models.FloatField("tamanho (MB)", default=0)
    destinos = models.CharField("destinos", max_length=500, blank=True)
    erro = models.TextField("erro", blank=True)
    criado_em = models.DateTimeField("iniciado em", auto_now_add=True)
    concluido_em = models.DateTimeField("concluído em", null=True, blank=True)

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "execução de backup"
        verbose_name_plural = "execuções de backup"

    def __str__(self):
        return f"Backup {self.criado_em:%d/%m %H:%M} — {self.get_status_display()}"

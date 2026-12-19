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

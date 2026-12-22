import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("prontuario", "0008_airun_output_encrypted"),
    ]

    operations = [
        migrations.CreateModel(
            name="Protocolo",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "nome",
                    models.CharField(max_length=120, verbose_name="nome do protocolo"),
                ),
                (
                    "indicacao",
                    models.CharField(
                        blank=True, max_length=200, verbose_name="indicação / queixa"
                    ),
                ),
                (
                    "pontos",
                    models.TextField(
                        help_text="Ex.: VG20, Yintang, C7, CS6, BP6",
                        verbose_name="pontos (separados por vírgula)",
                    ),
                ),
                (
                    "tecnicas",
                    models.CharField(
                        blank=True,
                        help_text="Ex.: moxa, ventosa, auriculoterapia",
                        max_length=200,
                        verbose_name="técnicas",
                    ),
                ),
                (
                    "observacoes",
                    models.TextField(
                        blank=True, verbose_name="observações / recomendações"
                    ),
                ),
                ("ativo", models.BooleanField(default=True, verbose_name="ativo")),
                (
                    "criado_em",
                    models.DateTimeField(
                        default=django.utils.timezone.now, verbose_name="criado em"
                    ),
                ),
            ],
            options={
                "verbose_name": "protocolo MTC",
                "verbose_name_plural": "protocolos MTC",
                "ordering": ["nome"],
            },
        ),
    ]

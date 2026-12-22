import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models

import core.crypto


class Migration(migrations.Migration):

    dependencies = [
        ("pacientes", "0006_patient_cobranca_customer_id"),
    ]

    operations = [
        migrations.AlterField(
            model_name="patient",
            name="telefone_idx",
            field=models.CharField(
                blank=True,
                db_index=True,
                max_length=64,
                null=True,
                verbose_name="índice cego do telefone",
            ),
        ),
        migrations.CreateModel(
            name="AnexoClinico",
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
                    "tipo",
                    models.CharField(
                        choices=[
                            ("foto_lingua", "Foto da língua"),
                            ("foto_pulso", "Foto / registro complementar"),
                            ("exame", "Exame (PDF / imagem)"),
                            ("outro", "Outro anexo"),
                        ],
                        default="exame",
                        max_length=20,
                        verbose_name="tipo",
                    ),
                ),
                (
                    "titulo",
                    core.crypto.EncryptedCharField(
                        blank=True, verbose_name="título / descrição"
                    ),
                ),
                (
                    "nome_original",
                    core.crypto.EncryptedCharField(
                        blank=True, verbose_name="nome original do arquivo"
                    ),
                ),
                (
                    "content_type",
                    models.CharField(
                        default="application/octet-stream",
                        max_length=120,
                        verbose_name="content-type",
                    ),
                ),
                (
                    "tamanho_bytes",
                    models.PositiveIntegerField(
                        default=0, verbose_name="tamanho (bytes)"
                    ),
                ),
                (
                    "arquivo_cifrado",
                    models.CharField(
                        max_length=255, verbose_name="caminho relativo cifrado"
                    ),
                ),
                (
                    "consentimento_ok",
                    models.BooleanField(
                        default=True, verbose_name="consentimento verificado"
                    ),
                ),
                (
                    "criado_em",
                    models.DateTimeField(
                        default=django.utils.timezone.now, verbose_name="criado em"
                    ),
                ),
                (
                    "patient",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="anexos",
                        to="pacientes.patient",
                    ),
                ),
            ],
            options={
                "verbose_name": "anexo clínico",
                "verbose_name_plural": "anexos clínicos",
                "ordering": ["-criado_em"],
            },
        ),
    ]

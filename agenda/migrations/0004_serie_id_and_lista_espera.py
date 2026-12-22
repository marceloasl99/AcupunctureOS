import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models

import core.crypto


class Migration(migrations.Migration):

    dependencies = [
        ("agenda", "0003_alter_appointment_nome_paciente_livre_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="appointment",
            name="serie_id",
            field=models.CharField(
                blank=True,
                db_index=True,
                max_length=36,
                verbose_name="id da série recorrente",
            ),
        ),
        migrations.CreateModel(
            name="ListaEspera",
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
                    "turno",
                    models.CharField(
                        choices=[
                            ("qualquer", "Qualquer horário"),
                            ("manha", "Manhã"),
                            ("tarde", "Tarde"),
                            ("noite", "Noite"),
                        ],
                        default="qualquer",
                        max_length=15,
                        verbose_name="turno preferencial",
                    ),
                ),
                (
                    "dias_preferidos",
                    models.CharField(
                        blank=True,
                        help_text="Ex.: Seg, Qua, Sex",
                        max_length=100,
                        verbose_name="dias preferidos",
                    ),
                ),
                (
                    "observacoes",
                    core.crypto.EncryptedTextField(
                        blank=True, verbose_name="observações"
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("aguardando", "Aguardando"),
                            ("agendado", "Encaixado / agendado"),
                            ("cancelado", "Cancelado"),
                        ],
                        default="aguardando",
                        max_length=15,
                        verbose_name="status",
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
                        related_name="lista_espera",
                        to="pacientes.patient",
                    ),
                ),
            ],
            options={
                "verbose_name": "item da lista de espera",
                "verbose_name_plural": "lista de espera",
                "ordering": ["criado_em"],
            },
        ),
    ]

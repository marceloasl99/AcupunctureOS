from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("prontuario", "0006_alter_anamnesis_payload_alter_anamnesis_transcricao_and_more")]
    operations = [
        migrations.AddField(
            model_name="sessionnote",
            name="cobranca_pendente",
            field=models.BooleanField(
                default=False,
                help_text="Atendimento salvo sem dados financeiros — aguarda baixa do profissional",
                verbose_name="cobrança pendente",
            ),
        ),
    ]

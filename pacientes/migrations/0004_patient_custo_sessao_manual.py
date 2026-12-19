from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('pacientes', '0003_patient_alertas_saude_patient_gestante_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='patient',
            name='custo_sessao_manual',
            field=models.DecimalField(blank=True, decimal_places=2, help_text='Deixe vazio para usar a estimativa automática (insumos + rateio de fixos)', max_digits=10, null=True, verbose_name='custo por sessão (R$)'),
        ),
    ]

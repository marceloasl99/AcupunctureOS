from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('prontuario', '0004_atendimentoaberto'),
    ]

    operations = [
        migrations.AddField(
            model_name='sessionnote',
            name='eva_dor',
            field=models.PositiveSmallIntegerField(blank=True, help_text='Escala visual analógica da dor relatada pelo paciente', null=True, verbose_name='EVA — dor atual (0-10)'),
        ),
    ]

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("agenda", "0004_serie_id_and_lista_espera"),
    ]

    operations = [
        migrations.AddField(
            model_name="appointment",
            name="is_bloqueio",
            field=models.BooleanField(default=False, verbose_name="bloqueio de agenda"),
        ),
    ]

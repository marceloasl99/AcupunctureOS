from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("financeiro", "0003_plano")]
    operations = [
        migrations.AddField(
            model_name="transaction",
            name="conta",
            field=models.CharField(
                blank=True,
                help_text="Conta do plano de contas (livro caixa/balancete)",
                max_length=40,
                verbose_name="conta contábil",
            ),
        ),
    ]

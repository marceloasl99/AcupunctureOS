from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('fiscal', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='documentofiscal',
            name='status',
            field=models.CharField(choices=[('rascunho', 'Rascunho'), ('emitido', 'Emitido'), ('cancelamento_solicitado', 'Cancelamento solicitado'), ('cancelado', 'Cancelado'), ('erro', 'Erro')], default='rascunho', max_length=25, verbose_name='status'),
        ),
        migrations.AddField(
            model_name='documentofiscal',
            name='numero_oficial',
            field=models.CharField(blank=True, max_length=30, verbose_name='nº NFS-e oficial'),
        ),
        migrations.AddField(
            model_name='documentofiscal',
            name='chave_acesso',
            field=models.CharField(blank=True, max_length=60, verbose_name='chave de acesso'),
        ),
        migrations.AddField(
            model_name='documentofiscal',
            name='codigo_verificacao',
            field=models.CharField(blank=True, max_length=30, verbose_name='código verificação'),
        ),
        migrations.AddField(
            model_name='documentofiscal',
            name='data_emissao_nfse',
            field=models.DateField(blank=True, null=True, verbose_name='data emissão NFS-e'),
        ),
        migrations.AddField(
            model_name='documentofiscal',
            name='motivo_cancelamento',
            field=models.CharField(blank=True, max_length=300, verbose_name='motivo cancelamento'),
        ),
    ]

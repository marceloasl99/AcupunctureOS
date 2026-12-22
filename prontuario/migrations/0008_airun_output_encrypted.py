import json

from django.db import migrations, models

import core.crypto


def criptografar_airun_output(apps, schema_editor):
    AIRun = apps.get_model("prontuario", "AIRun")
    for run in AIRun.objects.all().iterator():
        raw = run.output
        if raw in (None, ""):
            continue
        # se já for token Fernet válido (prefixo gAAAAA), pula
        if isinstance(raw, str) and raw.startswith("gAAAAA"):
            continue
        try:
            if isinstance(raw, str):
                obj = json.loads(raw)
            else:
                obj = raw
            serialized = json.dumps(obj, ensure_ascii=False, default=str)
        except Exception:
            serialized = str(raw)
        run.output = core.crypto.cifrar(serialized)
        # usa update direto p/ não criptografar duas vezes pelo field
        AIRun.objects.filter(pk=run.pk).update(output=run.output)


class Migration(migrations.Migration):

    dependencies = [
        ("prontuario", "0007_sessionnote_cobranca_pendente"),
    ]

    operations = [
        migrations.AlterField(
            model_name="airun",
            name="output",
            field=models.TextField(blank=True, default="{}", verbose_name="saída"),
        ),
        migrations.RunPython(criptografar_airun_output, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="airun",
            name="output",
            field=core.crypto.EncryptedJSONField(blank=True, default=dict, verbose_name="saída"),
        ),
    ]

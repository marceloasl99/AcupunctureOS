"""Criptografa dados já existentes (migração one-time pós-deploy).

Percorre todos os modelos com campos criptografados e regrava cada
registro — o campo Encrypted* aplica a cifra em get_prep_value, então
re-salvar converte texto plano em ciphertext. Idempotente: rodar de
novo não muda nada (já-cifrado não é re-cifrado porque a leitura
descriptografa e a escrita re-cifra o mesmo plaintext).

Uso:
    docker compose exec web python manage.py criptografar_dados
    docker compose exec web python manage.py criptografar_dados --verificar
"""

from django.apps import apps
from django.core.management.base import BaseCommand

from core.crypto import EncryptedCharField, EncryptedTextField

# modelos cujos campos devem ser migrados
MODELOS = [
    ("pacientes", "Patient"),
    ("prontuario", "Anamnesis"),
    ("prontuario", "SessionNote"),
    ("prontuario", "TreatmentPlan"),
    ("agenda", "SessionPackage"),
    ("agenda", "Appointment"),
    ("comunicacao", "Message"),
    ("financeiro", "Transaction"),
    ("fiscal", "DocumentoFiscal"),
]


class Command(BaseCommand):
    help = "Regrava registros para criptografar campos sensíveis em repouso"

    def add_arguments(self, parser):
        parser.add_argument(
            "--verificar", action="store_true",
            help="só reporta quantos registros têm campos criptografados vazios",
        )

    def handle(self, *args, **options):
        for app_label, model_name in MODELOS:
            model = apps.get_model(app_label, model_name)
            campos = [
                f.name for f in model._meta.fields
                if isinstance(f, (EncryptedCharField, EncryptedTextField))
            ]
            total = model.objects.count()
            if options["verificar"]:
                self.stdout.write(f"{model._meta.label}: {total} registro(s), campos: {', '.join(campos)}")
                continue
            n = 0
            for obj in model.objects.all().iterator(chunk_size=200):
                obj.save()
                n += 1
            self.stdout.write(self.style.SUCCESS(f"{model._meta.label}: {n}/{total} regravado(s)"))

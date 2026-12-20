"""Gera as chaves mestras de segurança do sistema.

- Chave de criptografia dos dados (Fernet/AES) — para ACUOS_DADOS_KEY
- Senha sugerida para os backups .zip (AES-256)

Uso:
    docker compose exec web python manage.py gerar_chaves

IMPORTANTE: guarde as saídas em local seguro (gerenciador de senhas).
Se a chave de dados for perdida, os dados criptografados NÃO podem ser
recuperados — backups antigos em claro continuam legíveis.
"""

import secrets

from cryptography.fernet import Fernet
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Gera chave de criptografia de dados e senha de backup"

    def handle(self, *args, **options):
        self.stdout.write(self.style.MIGRATE_HEADING("Chaves de segurança — AcupunctureOS\n"))
        self.stdout.write(
            "1) ACUOS_DADOS_KEY (criptografia dos dados dos pacientes):\n"
            f"   {Fernet.generate_key().decode()}\n"
        )
        self.stdout.write(
            "   → Coloque no .env como ACUOS_DADOS_KEY=<valor> e reinicie.\n"
            "   → Sem ela, o sistema gera e guarda uma chave própria em"
            " Ajustes (Setting DADOS_CHAVE).\n"
        )
        self.stdout.write(
            "2) BACKUP_SENHA (senha AES-256 dos arquivos .zip):\n"
            f"   {secrets.token_urlsafe(18)}\n"
            "   → Cadastre em Ajustes → 💾 Backup → 'Senha do arquivo .zip'.\n"
        )
        self.stdout.write(self.style.WARNING(
            "\n⚠️  Anote em papel/gerenciador de senhas AGORA — esta saída não é guardada."
            " Perder a chave de dados = dados criptografados irrecuperáveis."
        ))

"""Contadores de tarefas de IA/Whisper em execução.

As tasks rodam no qcluster (worker) e não deixam rastro no banco enquanto
executam — estas funções mantêm contadores em Settings para o indicador
do menu lateral. São zeradas na subida do worker (AppConfig.ready).
"""

from .models import Setting

CHAVES = ("PROC_IA", "PROC_WHISPER")


def iniciar(chave: str):
    atual = int(Setting.get(chave, "0") or 0)
    Setting.set(chave, str(atual + 1), descricao="Tarefas em processamento")


def finalizar(chave: str):
    atual = int(Setting.get(chave, "0") or 0)
    Setting.set(chave, str(max(0, atual - 1)), descricao="Tarefas em processamento")


def contagem(chave: str) -> int:
    try:
        return int(Setting.get(chave, "0") or 0)
    except (TypeError, ValueError):
        return 0


def zerar_tudo():
    for c in CHAVES:
        Setting.set(c, "0", descricao="Tarefas em processamento")

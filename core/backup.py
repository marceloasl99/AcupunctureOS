"""Backup do sistema: dump do Postgres + arquivos de mídia.

Gera um .zip em /app/backups (volume persistente), aplica retenção local e
distribui para os destinos configurados (e-mail via SMTP local, FTP/FTPS via
ftplib). Agendado via django-q conforme BACKUP_FREQ/BACKUP_HORA.
"""

import ftplib
import gzip
import io
import logging
import os
import shutil
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path

from django.conf import settings as dj_settings
from django.core.mail import EmailMessage, get_connection
from django.utils import timezone

from .models import BackupRun, Setting

logger = logging.getLogger(__name__)

BACKUP_DIR = Path(os.environ.get("BACKUP_DIR", "/app/backups"))
MEDIA_DIR = Path(dj_settings.MEDIA_ROOT)

CRON_NAMES = "backup_site"


def _setting(chave, default=""):
    return Setting.get(chave, default)


def backup_ativo() -> bool:
    return _setting("BACKUP_ATIVO", "0") == "1"


def backup_senha() -> str:
    """Senha do zip de backup (AES-256). Setting ou env BACKUP_SENHA."""
    return (
        _setting("BACKUP_SENHA", "").strip()
        or os.environ.get("BACKUP_SENHA", "").strip()
    )


def _pg_env():
    db = dj_settings.DATABASES["default"]
    env = dict(os.environ)
    env["PGPASSWORD"] = db.get("PASSWORD") or ""
    return db, env


def _dump_postgres(dest: Path):
    """pg_dump completo (schema + dados) compactado em gzip."""
    db, env = _pg_env()
    sql_path = dest / "dump.sql"
    with open(sql_path, "wb") as f:
        subprocess.run(
            [
                "pg_dump",
                "-h", db["HOST"],
                "-p", str(db["PORT"] or 5432),
                "-U", db["USER"],
                "-d", db["NAME"],
                "--no-owner",
                "--clean",
                "--if-exists",
            ],
            stdout=f,
            stderr=subprocess.PIPE,
            env=env,
            check=True,
        )
    gz_path = dest / "dump.sql.gz"
    with open(sql_path, "rb") as src, gzip.open(gz_path, "wb") as dst:
        shutil.copyfileobj(src, dst)
    sql_path.unlink()
    return gz_path


# diretórios de mídia que NÃO entram no backup (cache/modelos rebaixáveis)
MEDIA_EXCLUIR = {"whisper_models", ".locks"}
MEDIA_EXCLUIR_FILES = {"CACHEDIR.TAG"}


def _pack_media(dest: Path):
    """Compacta /app/media em tar.gz, excluindo caches e modelos de IA
    (whisper_models são rebaixados automaticamente — não são dado do usuário)."""
    if not MEDIA_DIR.exists():
        return None
    out = dest / "media.tar.gz"
    base = MEDIA_DIR.parent
    with tarfile.open(out, "w:gz") as tar:
        for root, dirs, files in os.walk(MEDIA_DIR):
            dirs[:] = [d for d in dirs if d not in MEDIA_EXCLUIR]
            for fname in files:
                if fname in MEDIA_EXCLUIR_FILES:
                    continue
                full = Path(root) / fname
                tar.add(full, arcname=str(full.relative_to(base)))
    return out


def _smtp_conn():
    try:
        port = int(_setting("EMAIL_PORT", "25") or 25)
    except ValueError:
        port = 25
    return get_connection(
        host=_setting("EMAIL_HOST", "172.18.0.1"),
        port=port,
        username=_setting("EMAIL_HOST_USER", "") or None,
        password=_setting("EMAIL_HOST_PASSWORD", "") or None,
        use_tls=_setting("EMAIL_USE_TLS", "") == "1",
        fail_silently=False,
    )


def _enviar_email(anexo_path: Path, tamanho_mb: float):
    destino = _setting("BACKUP_EMAIL_PARA", "").strip()
    if not destino:
        return False, "BACKUP_EMAIL_PARA vazio"
    conn = _smtp_conn()
    msg = EmailMessage(
        subject=f"AcupunctureOS — backup {timezone.now():%d/%m/%Y %H:%M}",
        body=(
            f"Backup automático do AcupunctureOS.\n\n"
            f"Arquivo: {anexo_path.name}\nTamanho: {tamanho_mb:.1f} MB\n"
            f"Contém: dump completo do banco (pacientes, agenda, prontuário, "
            f"fiscal, financeiro) + arquivos de mídia.\n\n"
            f"Para restaurar: ver seção 'Backup' nos Ajustes / README."
        ),
        from_email=_setting("EMAIL_FROM", "") or None,
        to=[destino],
        connection=conn,
    )
    msg.attach(
        anexo_path.name,
        anexo_path.read_bytes(),
        "application/zip",
    )
    msg.send(fail_silently=False)
    return True, "enviado"


def _conectar_ftp():
    """Conecta no FTP configurado e devolve (ftp, path). Levanta exceção em falha."""
    host = _setting("BACKUP_FTP_HOST", "").strip()
    user = _setting("BACKUP_FTP_USER", "")
    password = _setting("BACKUP_FTP_PASS", "")
    path = _setting("BACKUP_FTP_PATH", "/").strip() or "/"
    try:
        port = int(_setting("BACKUP_FTP_PORT", "21") or 21)
    except ValueError:
        port = 21
    use_tls = _setting("BACKUP_FTP_TLS", "") == "1"

    ftp_cls = ftplib.FTP_TLS if use_tls else ftplib.FTP
    ftp = ftp_cls()
    ftp.connect(host, port, timeout=30)
    if use_tls:
        ftp.prot_p()
    ftp.login(user, password)
    try:
        ftp.cwd(path)
    except ftplib.error_perm:
        ftp.quit()
        raise ValueError(f"diretório remoto '{path}' não existe no FTP")
    return ftp, path


def _enviar_ftp(anexo_path: Path):
    host = _setting("BACKUP_FTP_HOST", "").strip()
    if not host:
        return False, "BACKUP_FTP_HOST vazio"
    path = _setting("BACKUP_FTP_PATH", "/").strip() or "/"
    ftp, _ = _conectar_ftp()
    try:
        with open(anexo_path, "rb") as f:
            ftp.storbinary(f"STOR {anexo_path.name}", f)
        return True, f"enviado para ftp://{host}{path}"
    finally:
        try:
            ftp.quit()
        except Exception:  # noqa: BLE001
            pass


def testar_email() -> tuple[bool, str]:
    """Envia um e-mail de teste para BACKUP_EMAIL_PARA usando o SMTP configurado."""
    destino = _setting("BACKUP_EMAIL_PARA", "").strip()
    if not destino:
        return False, "E-mail de destino não configurado — salve os ajustes primeiro."
    msg = EmailMessage(
        subject="AcupunctureOS — teste de backup",
        body=(
            "Este é um e-mail de teste da configuração de backup do AcupunctureOS.\n\n"
            "Se você recebeu, o envio de backups por e-mail está funcionando."
        ),
        from_email=_setting("EMAIL_FROM", "") or None,
        to=[destino],
        connection=_smtp_conn(),
    )
    msg.send(fail_silently=False)
    return True, f"e-mail de teste enviado para {destino}"


def testar_ftp() -> tuple[bool, str]:
    """Testa conexão/login/listagem no FTP configurado (sem enviar arquivo)."""
    host = _setting("BACKUP_FTP_HOST", "").strip()
    if not host:
        return False, "Servidor FTP não configurado — salve os ajustes primeiro."
    ftp, path = _conectar_ftp()
    try:
        itens = ftp.nlst()[:10]
    finally:
        try:
            ftp.quit()
        except Exception:  # noqa: BLE001
            pass
    return True, f"conectado em {host}{path} — {len(itens)} item(ns) no diretório"


def _aplicar_retencao(dias: int):
    """Política de retenção:

    - mantém TODOS os backups dos últimos `dias` dias (diários);
    - para backups mais antigos, mantém apenas 1 por mês (o mais recente
      de cada mês — arquivo histórico);
    - o backup mais recente nunca é apagado.
    """
    import time

    zips = sorted(
        BACKUP_DIR.glob("acuos-backup-*.zip"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not zips:
        return
    cutoff = timezone.now().timestamp() - max(1, dias) * 86400
    manter = {zips[0]}  # o mais recente sempre fica
    for p in zips:
        if p.stat().st_mtime >= cutoff:
            manter.add(p)
    # 1 por mês entre os antigos (zips já vem do mais novo p/ o mais velho)
    vistos_meses = set()
    for p in zips:
        if p in manter:
            continue
        mes = time.strftime("%Y-%m", time.localtime(p.stat().st_mtime))
        if mes not in vistos_meses:
            vistos_meses.add(mes)
            manter.add(p)
    for antigo in zips:
        if antigo not in manter:
            try:
                antigo.unlink()
            except OSError:
                pass


def run_backup(incluir_media: bool | None = None) -> BackupRun:
    """Executa o backup completo. Retorna o BackupRun registrado.

    incluir_media=None → usa a configuração; True/False → força o modo
    (usado pelo "Gerar backup agora" com escolha na hora).
    """
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    run = BackupRun.objects.create(status="rodando")
    destinos = []
    try:
        ts = timezone.now().strftime("%Y%m%d-%H%M%S")
        with tempfile.TemporaryDirectory(prefix="bkp_", dir=str(BACKUP_DIR)) as tmp:
            work = Path(tmp)
            dump = _dump_postgres(work)
            partes = [(dump.name, dump)]
            quer_media = (
                _setting("BACKUP_INCLUIR_MEDIA", "1") == "1"
                if incluir_media is None
                else incluir_media
            )
            if quer_media:
                media = _pack_media(work)
                if media:
                    partes.append((media.name, media))
            modo = "completo" if quer_media else "simples"
            zip_path = BACKUP_DIR / f"acuos-backup-{modo}-{ts}.zip"
            n = 2
            while zip_path.exists():
                zip_path = BACKUP_DIR / f"acuos-backup-{modo}-{ts}-{n}.zip"
                n += 1
            senha = backup_senha()
            if senha:
                import pyzipper

                with pyzipper.AESZipFile(
                    zip_path, "w",
                    compression=pyzipper.ZIP_DEFLATED,
                    encryption=pyzipper.WZ_AES,
                ) as z:
                    z.pwd = senha.encode("utf-8")
                    for nome, p in partes:
                        z.write(p, nome)
            else:
                with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
                    for nome, p in partes:
                        z.write(p, nome)

        tamanho_mb = zip_path.stat().st_size / 1_048_576
        run.arquivo = zip_path.name
        run.modo = modo
        run.tamanho_mb = round(tamanho_mb, 2)

        # distribuição
        if _setting("BACKUP_EMAIL", "0") == "1":
            try:
                ok, det = _enviar_email(zip_path, tamanho_mb)
                destinos.append(f"email:{det}")
            except Exception as e:  # noqa: BLE001
                destinos.append(f"email:ERRO {str(e)[:150]}")
        if _setting("BACKUP_FTP", "0") == "1" and _setting("BACKUP_FTP_HOST", ""):
            try:
                ok, det = _enviar_ftp(zip_path)
                destinos.append(f"ftp:{det}")
            except Exception as e:  # noqa: BLE001
                destinos.append(f"ftp:ERRO {str(e)[:150]}")

        run.destinos = ", ".join(destinos) or "somente local"
        try:
            dias = int(_setting("BACKUP_RETENCAO", "30") or 30)
        except ValueError:
            dias = 30
        _aplicar_retencao(dias)

        run.status = "concluido"
        run.concluido_em = timezone.now()
        run.save()
        return run
    except Exception as e:  # noqa: BLE001
        logger.exception("Backup falhou")
        run.status = "erro"
        run.erro = str(e)[:500]
        run.concluido_em = timezone.now()
        run.destinos = ", ".join(destinos) or "—"
        run.save()
        return run


def backup_agendado(*args, **kwargs):
    """Task django-q: roda o backup (chamada pelo agendamento)."""
    if not backup_ativo():
        logger.info("Backup agendado ignorado: BACKUP_ATIVO != 1")
        return None
    return run_backup().pk


def sincronizar_agendamento():
    """Cria/atualiza/remove o Schedule do django-q conforme os ajustes."""
    from django_q.models import Schedule
    from django_q.tasks import schedule as q_schedule

    Schedule.objects.filter(name=CRON_NAMES).delete()
    if not backup_ativo():
        return
    freq = _setting("BACKUP_FREQ", "diario")
    try:
        hora = int(_setting("BACKUP_HORA", "3") or 3)
    except ValueError:
        hora = 3
    hora = max(0, min(23, hora))
    minuto = 17  # minuto fixo fora do pico
    cron = f"{minuto} {hora} * * *" if freq == "diario" else f"{minuto} {hora} * * 0"
    q_schedule(
        "core.backup.backup_agendado",
        schedule_type=Schedule.CRON,
        cron=cron,
        name=CRON_NAMES,
    )
    logger.info("Backup agendado: cron=%s", cron)


def backup_dir_tem_arquivos() -> bool:
    return BACKUP_DIR.exists() and any(BACKUP_DIR.glob("acuos-backup-*.zip"))


# ---------------------------------------------------------------------------
# Restauração
# ---------------------------------------------------------------------------

# Marker fora do banco: a própria restauração substitui o banco inteiro,
# então qualquer registro em BackupRun criado antes seria apagado pelo restore.
RESTORE_MARK = BACKUP_DIR / ".restore_em_andamento"


def restauracao_em_andamento() -> bool:
    """True se há restore rodando. Marker expira em 1h (worker pode ter morrido)."""
    try:
        return (timezone.now().timestamp() - RESTORE_MARK.stat().st_mtime) < 3600
    except OSError:
        return False


def _psql_cmd(db, env, extra=None):
    cmd = [
        "psql",
        "-h", db["HOST"],
        "-p", str(db["PORT"] or 5432),
        "-U", db["USER"],
        "-d", db["NAME"],
    ]
    return cmd + (extra or [])


def _executar_restore(origem: BackupRun):
    """Restaura dump.sql.gz + media.tar.gz de `origem` no banco/mídia atuais."""
    zip_path = BACKUP_DIR / origem.arquivo
    if not origem.arquivo or not zip_path.exists():
        raise FileNotFoundError(f"arquivo de backup não encontrado: {origem.arquivo}")

    db, env = _pg_env()
    with tempfile.TemporaryDirectory(prefix="restore_", dir=str(BACKUP_DIR)) as tmp:
        work = Path(tmp)
        senha = backup_senha()
        try:
            if senha:
                import pyzipper

                with pyzipper.AESZipFile(zip_path) as z:
                    z.pwd = senha.encode("utf-8")
                    z.extractall(work)
            else:
                with zipfile.ZipFile(zip_path) as z:
                    z.extractall(work)
        except Exception as e:
            msg = str(e).lower()
            if ("password" in msg or "encrypt" in msg
                    or not zipfile.is_zipfile(zip_path)):
                raise RuntimeError(
                    "Backup criptografado e senha incorreta/ausente — "
                    "verifique a senha do backup (Ajustes → 💾 Backup)"
                ) from e
            raise

        dump_gz = work / "dump.sql.gz"
        if not dump_gz.exists():
            raise FileNotFoundError("dump.sql.gz ausente no backup")

        # derruba conexões ativas para não travar o restore
        subprocess.run(
            _psql_cmd(db, env, ["-qc",
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                "WHERE datname = current_database() AND pid <> pg_backend_pid()"]),
            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        # restaura o dump (já contém DROP ... IF EXISTS por causa do --clean).
        # Filtra 'transaction_timeout' — backups antigos feitos com pg_dump 17
        # têm SETs que o servidor PG16 não reconhece.
        proc = subprocess.Popen(
            _psql_cmd(db, env, ["-v", "ON_ERROR_STOP=1", "-q"]),
            stdin=subprocess.PIPE, env=env,
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        with gzip.open(dump_gz, "rb") as src:
            for line in src:
                if b"transaction_timeout" in line:
                    continue
                proc.stdin.write(line)
        proc.stdin.close()
        proc.wait()
        err = proc.stderr.read()
        if proc.returncode != 0:
            raise RuntimeError(f"psql falhou: {err.decode()[:400]}")

        media_tar = work / "media.tar.gz"
        if media_tar.exists():
            with tarfile.open(media_tar) as t:
                t.extractall(MEDIA_DIR.parent, filter="data")


def restaurar_backup_task(origem_id: int):
    """Task django-q: executa a restauração de forma assíncrona.

    O restore substitui o banco inteiro — por isso o andamento é marcado num
    arquivo (RESTORE_MARK) e o registro final de BackupRun só é criado depois,
    já sobre o banco restaurado.
    """
    origem = BackupRun.objects.get(pk=origem_id)
    arquivo = origem.arquivo
    RESTORE_MARK.write_text(timezone.now().isoformat())
    try:
        _executar_restore(origem)
        status, erro, destinos = "concluido", "", f"restaurado de {arquivo}"
        logger.warning("Restauração concluída a partir de %s", arquivo)
    except Exception as e:  # noqa: BLE001
        logger.exception("Restauração falhou")
        status, erro, destinos = "erro", str(e)[:500], ""
    finally:
        try:
            RESTORE_MARK.unlink(missing_ok=True)
        except OSError:
            pass

    # a conexão Django foi derrubada pelo pg_terminate_backend — força reconexão
    from django.core.management import call_command
    from django.db import connection

    connection.close()
    # o dump pode ser de uma versão mais antiga do schema — reaplica migrations
    try:
        call_command("migrate", interactive=False, verbosity=0)
    except Exception:  # noqa: BLE001
        logger.exception("migrate pós-restore falhou")
    BackupRun.objects.create(
        tipo="restauracao",
        status=status,
        arquivo=arquivo,
        destinos=destinos,
        erro=erro,
        concluido_em=timezone.now(),
    )
    return status

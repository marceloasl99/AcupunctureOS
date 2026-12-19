import logging
import os
import tempfile

from django.conf import settings as djsettings

from core.models import Setting

from .providers import AIProviderError

logger = logging.getLogger(__name__)


class LocalWhisperProvider:
    """Transcrição local com faster-whisper (CTranslate2) — sem API externa.

    Roda dentro do worker. O modelo é baixado uma única vez para
    MEDIA_ROOT/whisper_models (volume persistente) e fica em cache.
    """

    name = "local-whisper"
    label = "Whisper local"

    MODELOS = {
        "tiny": "tiny (~75 MB) — mais rápido, menos preciso",
        "base": "base (~145 MB) — equilíbrio (padrão)",
        "small": "small (~460 MB) — mais preciso, mais lento",
        "medium": "medium (~1.5 GB) — máximo, pesado p/ VPS pequena",
    }

    def __init__(self):
        self.model_size = (
            Setting.get(
                "WHISPER_LOCAL_MODEL",
                os.environ.get("WHISPER_LOCAL_MODEL", ""),
            )
            or "base"
        )
        self.download_root = os.path.join(djsettings.MEDIA_ROOT, "whisper_models")
        self._model = None

    @property
    def whisper_model(self):
        return f"faster-whisper-{self.model_size}"

    def disponivel(self) -> bool:
        try:
            import faster_whisper  # noqa: F401
            return True
        except ImportError:
            return False

    def _get_model(self):
        if self._model is None:
            from faster_whisper import WhisperModel

            os.makedirs(self.download_root, exist_ok=True)
            self._model = WhisperModel(
                self.model_size,
                device="cpu",
                compute_type="int8",
                cpu_threads=4,
                download_root=self.download_root,
            )
            logger.info("Whisper local carregado: %s", self.model_size)
        return self._model

    def transcrever_audio(self, audio_bytes: bytes, filename: str, content_type: str) -> str:
        if not self.disponivel():
            raise AIProviderError(
                "Whisper local indisponível — pacote faster-whisper não instalado no worker"
            )
        ext = filename.rsplit(".", 1)[-1].lower() or "webm"
        with tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False) as tmp:
            tmp.write(audio_bytes)
            path = tmp.name
        try:
            model = self._get_model()
            segments, _info = model.transcribe(
                path, language="pt", beam_size=5, vad_filter=True
            )
            texto = " ".join(s.text.strip() for s in segments).strip()
            if not texto:
                raise AIProviderError("Whisper local não detectou fala no áudio")
            return texto
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass

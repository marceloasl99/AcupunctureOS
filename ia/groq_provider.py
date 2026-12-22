import httpx
from django.conf import settings

from core.models import Setting

from .providers import AIProviderError

GROQ_BASE = "https://api.groq.com/openai/v1"


class GroqProvider:
    """Usado apenas para transcrição de áudio (Whisper)."""

    name = "groq"

    def __init__(self):
        import os

        self.api_key = Setting.get("GROQ_API_KEY", os.environ.get("GROQ_API_KEY", ""))
        self.whisper_model = Setting.get(
            "GROQ_WHISPER_MODEL",
            os.environ.get("GROQ_WHISPER_MODEL", "whisper-large-v3-turbo"),
        )

    def disponivel(self) -> bool:
        return bool(self.api_key)

    def _headers(self):
        return {"Authorization": f"Bearer {self.api_key}"}

    def transcrever_audio(self, audio_bytes: bytes, filename: str, content_type: str) -> str:
        from .audio_utils import limpar_mime

        if not self.disponivel():
            raise AIProviderError("GROQ_API_KEY não configurada")
        mime_limpo = limpar_mime(content_type) or "audio/webm"
        with httpx.Client(timeout=120) as client:
            resp = client.post(
                f"{GROQ_BASE}/audio/transcriptions",
                headers=self._headers(),
                files={"file": (filename, audio_bytes, mime_limpo)},
                data={"model": self.whisper_model, "language": "pt", "response_format": "text"},
            )
        if resp.status_code != 200:
            raise AIProviderError(f"Groq Whisper {resp.status_code}: {resp.text[:500]}")
        return resp.text.strip()

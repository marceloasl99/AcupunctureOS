import logging
import os

from core.models import Setting

logger = logging.getLogger(__name__)


class AIProviderError(Exception):
    pass


def _setting(chave, env=None, default=""):
    return Setting.get(chave, os.environ.get(env or chave, default))


def _extrair_json(texto: str) -> dict:
    """Parseia JSON de uma resposta de LLM, tolerando markdown."""
    import json

    texto = texto.strip()
    if texto.startswith("```"):
        partes = texto.split("```")
        texto = partes[1] if len(partes) > 1 else texto
        if texto.startswith("json"):
            texto = texto[4:]
        texto = texto.strip()
    try:
        return json.loads(texto)
    except json.JSONDecodeError:
        # tenta recortar o primeiro objeto JSON balanceado
        ini = texto.find("{")
        fim = texto.rfind("}")
        if ini != -1 and fim > ini:
            try:
                return json.loads(texto[ini : fim + 1])
            except json.JSONDecodeError:
                pass
        return {"texto": texto}


class BaseProvider:
    """Interface comum dos providers de LLM."""

    name = ""
    label = ""
    model_setting = ""
    default_model = ""

    def __init__(self):
        self.api_key = ""
        self.model = _setting(self.model_setting, default=self.default_model)

    def disponivel(self) -> bool:
        return True

    def completar(self, system_prompt: str, user_prompt: str, json_mode: bool = True) -> dict:
        raise NotImplementedError

    def list_models(self) -> list[str]:
        """Retorna IDs de modelos disponíveis no provedor."""
        return []

    def testar(self) -> str:
        """Chamada mínima para validar credenciais/modelo."""
        r = self.completar(
            "Responda apenas JSON.",
            '{"ok": true} — responda {"ok": true}',
            json_mode=True,
        )
        return f"OK — modelo {self.model} respondeu"


class OpenAICompatProvider(BaseProvider):
    """Providers compatíveis com a API OpenAI (/chat/completions + /models).

    Cobre: Groq, OpenRouter, OpenAI direto e Ollama (local).
    """

    base_url = ""
    api_key_setting = ""
    env_key = ""
    needs_key = True
    extra_headers = {}

    def __init__(self):
        super().__init__()
        self.base_url = self.base_url.rstrip("/")
        self.api_key = _setting(self.api_key_setting, self.env_key)

    def disponivel(self) -> bool:
        return (not self.needs_key) or bool(self.api_key)

    def _headers(self):
        h = {"Content-Type": "application/json"}
        if self.api_key:
            h["Authorization"] = f"Bearer {self.api_key}"
        h.update(self.extra_headers)
        return h

    def completar(self, system_prompt: str, user_prompt: str, json_mode: bool = True) -> dict:
        import httpx

        if not self.disponivel():
            raise AIProviderError(
                f"{self.label}: chave de API não configurada (Ajustes → Provedor de IA)"
            )
        payload = {
            "model": self.model,
            "max_tokens": 4096,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
            payload["messages"][1]["content"] += (
                "\n\nResponda APENAS com JSON válido, sem markdown nem texto extra."
            )

        with httpx.Client(timeout=180) as client:
            resp = client.post(
                f"{self.base_url}/chat/completions",
                headers=self._headers(),
                json=payload,
            )
        if resp.status_code != 200:
            raise AIProviderError(f"{self.label} {resp.status_code}: {resp.text[:500]}")

        data = resp.json()
        content = data["choices"][0]["message"]["content"] or ""
        usage = data.get("usage", {})
        parsed = _extrair_json(content) if json_mode else {"texto": content}
        parsed["_meta"] = {
            "provider": self.name,
            "modelo": self.model,
            "tokens_entrada": usage.get("prompt_tokens", 0),
            "tokens_saida": usage.get("completion_tokens", 0),
        }
        return parsed

    def list_models(self) -> list[str]:
        import httpx

        try:
            with httpx.Client(timeout=30) as client:
                resp = client.get(f"{self.base_url}/models", headers=self._headers())
            if resp.status_code != 200:
                return []
            data = resp.json()
            return [m.get("id", "") for m in data.get("data", []) if m.get("id")]
        except Exception as e:  # noqa: BLE001
            logger.warning("list_models %s falhou: %s", self.name, e)
            return []


class ClaudeProvider(BaseProvider):
    """Provider de LLM via API da Anthropic (Claude)."""

    name = "claude"
    label = "Anthropic Claude"
    model_setting = "CLAUDE_MODEL"
    default_model = "claude-haiku-4-5"
    api_key_setting = "ANTHROPIC_API_KEY"

    def __init__(self):
        super().__init__()
        self.api_key = _setting(self.api_key_setting, "ANTHROPIC_API_KEY")

    def disponivel(self) -> bool:
        return bool(self.api_key)

    def completar(self, system_prompt: str, user_prompt: str, json_mode: bool = True) -> dict:
        import json

        import httpx

        if not self.disponivel():
            raise AIProviderError("Chave da API Anthropic não configurada (Ajustes)")

        payload = {
            "model": self.model,
            "max_tokens": 4096,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        if json_mode:
            payload["messages"][0]["content"] += (
                "\n\nResponda APENAS com JSON válido, sem markdown nem texto extra."
            )

        with httpx.Client(timeout=180) as client:
            resp = client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json=payload,
            )
        if resp.status_code != 200:
            raise AIProviderError(f"Claude API {resp.status_code}: {resp.text[:500]}")

        data = resp.json()
        content = "".join(b.get("text", "") for b in data.get("content", []))
        usage = data.get("usage", {})
        parsed = _extrair_json(content) if json_mode else {"texto": content}
        parsed["_meta"] = {
            "provider": self.name,
            "modelo": self.model,
            "tokens_entrada": usage.get("input_tokens", 0),
            "tokens_saida": usage.get("output_tokens", 0),
        }
        return parsed

    def list_models(self) -> list[str]:
        import httpx

        try:
            with httpx.Client(timeout=30) as client:
                resp = client.get(
                    "https://api.anthropic.com/v1/models",
                    headers={
                        "x-api-key": self.api_key,
                        "anthropic-version": "2023-06-01",
                    },
                )
            if resp.status_code != 200:
                return []
            return [m.get("id", "") for m in resp.json().get("data", []) if m.get("id")]
        except Exception as e:  # noqa: BLE001
            logger.warning("list_models claude falhou: %s", e)
            return []

    def transcrever_audio(self, *args, **kwargs):
        raise AIProviderError(
            "Claude não transcreve áudio — configure Groq Whisper ou cole a transcrição"
        )


class GroqLLMProvider(OpenAICompatProvider):
    name = "groq"
    label = "Groq"
    base_url = "https://api.groq.com/openai/v1"
    api_key_setting = "GROQ_API_KEY"
    env_key = "GROQ_API_KEY"
    model_setting = "GROQ_LLM_MODEL"
    default_model = "llama-3.3-70b-versatile"


class OpenRouterProvider(OpenAICompatProvider):
    name = "openrouter"
    label = "OpenRouter"
    base_url = "https://openrouter.ai/api/v1"
    api_key_setting = "OPENROUTER_API_KEY"
    env_key = "OPENROUTER_API_KEY"
    model_setting = "OPENROUTER_MODEL"
    default_model = "meta-llama/llama-3.3-70b-instruct"

    def __init__(self):
        super().__init__()
        site = _setting("SITE_URL", default="")
        self.extra_headers = {
            "HTTP-Referer": site or "http://localhost",
            "X-Title": "Lanhoso",
        }


class OpenAIProvider(OpenAICompatProvider):
    name = "openai"
    label = "OpenAI"
    base_url = "https://api.openai.com/v1"
    api_key_setting = "OPENAI_API_KEY"
    env_key = "OPENAI_API_KEY"
    model_setting = "OPENAI_MODEL"
    default_model = "gpt-4o-mini"


class OllamaProvider(OpenAICompatProvider):
    """LLM local via Ollama — sem chave, rodando na mesma máquina ou LAN."""

    name = "ollama"
    label = "Ollama (local)"
    api_key_setting = ""
    env_key = ""
    needs_key = False
    model_setting = "OLLAMA_MODEL"
    default_model = "llama3.1"

    def __init__(self):
        super().__init__()
        self.base_url = _setting(
            "OLLAMA_BASE_URL",
            "OLLAMA_BASE_URL",
            "http://localhost:11434/v1",
        ).rstrip("/")
        # garante que api_key vazio não quebre header
        self.api_key = ""


PROVIDERS = {
    "claude": ClaudeProvider,
    "groq": GroqLLMProvider,
    "openrouter": OpenRouterProvider,
    "openai": OpenAIProvider,
    "ollama": OllamaProvider,
}

PROVIDER_LABELS = {k: v.label for k, v in PROVIDERS.items()}


def get_provider(name: str | None = None) -> BaseProvider:
    name = name or _setting("LLM_PROVIDER", "LLM_PROVIDER", "claude")
    cls = PROVIDERS.get(name, ClaudeProvider)
    return cls()


def get_llm_provider() -> BaseProvider:
    return get_provider()


TRANSCRICAO_PROVIDERS = {
    "groq": "Groq Whisper (API)",
    "local": "Whisper local (faster-whisper, sem API)",
}


def get_transcription_provider():
    """Retorna o provider de transcrição configurado em TRANSCRICAO_PROVIDER."""
    prov = _setting("TRANSCRICAO_PROVIDER", "TRANSCRICAO_PROVIDER", "groq")
    if prov == "local":
        from .whisper_local import LocalWhisperProvider

        p = LocalWhisperProvider()
        if p.disponivel():
            return p
        logger.warning("TRANSCRICAO_PROVIDER=local mas faster-whisper ausente")
        return None
    if _setting("GROQ_API_KEY", "GROQ_API_KEY"):
        from .groq_provider import GroqProvider

        return GroqProvider()
    return None

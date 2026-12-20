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
    api_key_setting = ""
    env_key = ""

    def __init__(self):
        self.model = _setting(self.model_setting, default=self.default_model)
        self.key_entries = self._load_key_entries()
        self.api_keys = [
            e["key"] for e in self.key_entries if e.get("ativo", True)
        ]
        self.api_key = self.api_keys[0] if self.api_keys else ""

    @property
    def keys_setting(self):
        return f"IA_KEYS_{self.name.upper()}" if self.name else ""

    def _load_key_entries(self) -> list[dict]:
        """Chaves de API do provedor.

        Fonte primária: Setting IA_KEYS_<PROV> (JSON [{id,label,key,ativo}]).
        Fallback: Setting legado <PROV>_API_KEY / variável de ambiente.
        """
        import json

        entries = []
        raw = _setting(self.keys_setting, default="") if self.keys_setting else ""
        if raw:
            try:
                for it in json.loads(raw):
                    if isinstance(it, dict):
                        k = (it.get("key") or "").strip()
                        if k:
                            entries.append(
                                {
                                    "id": it.get("id", ""),
                                    "label": it.get("label", ""),
                                    "key": k,
                                    "ativo": bool(it.get("ativo", True)),
                                }
                            )
                    else:
                        k = str(it).strip()
                        if k:
                            entries.append(
                                {"id": "", "label": "", "key": k, "ativo": True}
                            )
            except (json.JSONDecodeError, TypeError, AttributeError):
                logger.warning("IA_KEYS_%s inválido, ignorando", self.name)
        if not entries and self.api_key_setting:
            k = _setting(self.api_key_setting, self.env_key)
            if k:
                entries.append(
                    {"id": "", "label": "principal", "key": k, "ativo": True}
                )
        return entries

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

    def disponivel(self) -> bool:
        return (not self.needs_key) or bool(self.api_keys)

    def _headers(self, api_key=None):
        h = {"Content-Type": "application/json"}
        key = api_key if api_key is not None else self.api_key
        if key:
            h["Authorization"] = f"Bearer {key}"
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
            "max_tokens": 16384,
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

        keys = self.api_keys or ([self.api_key] if self.api_key else [""])
        errors = []
        data = None
        with httpx.Client(timeout=180) as client:
            for key in keys:
                try:
                    resp = client.post(
                        f"{self.base_url}/chat/completions",
                        headers=self._headers(key),
                        json=payload,
                    )
                except Exception as e:  # noqa: BLE001
                    errors.append(str(e)[:200])
                    continue
                if resp.status_code == 200:
                    data = resp.json()
                    break
                errors.append(f"{resp.status_code}: {resp.text[:200]}")
        if data is None:
            raise AIProviderError(
                f"{self.label}: todas as {len(keys)} chave(s) falharam — {errors[-1] if errors else 'sem resposta'}"
            )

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
    env_key = "ANTHROPIC_API_KEY"

    def disponivel(self) -> bool:
        return bool(self.api_keys)

    def completar(self, system_prompt: str, user_prompt: str, json_mode: bool = True) -> dict:
        import json

        import httpx

        if not self.disponivel():
            raise AIProviderError("Chave da API Anthropic não configurada (Ajustes)")

        payload = {
            "model": self.model,
            "max_tokens": 16384,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        if json_mode:
            payload["messages"][0]["content"] += (
                "\n\nResponda APENAS com JSON válido, sem markdown nem texto extra."
            )

        keys = self.api_keys or [""]
        errors = []
        data = None
        with httpx.Client(timeout=180) as client:
            for key in keys:
                try:
                    resp = client.post(
                        "https://api.anthropic.com/v1/messages",
                        headers={
                            "x-api-key": key,
                            "anthropic-version": "2023-06-01",
                            "content-type": "application/json",
                        },
                        json=payload,
                    )
                except Exception as e:  # noqa: BLE001
                    errors.append(str(e)[:200])
                    continue
                if resp.status_code == 200:
                    data = resp.json()
                    break
                errors.append(f"{resp.status_code}: {resp.text[:200]}")
        if data is None:
            raise AIProviderError(
                f"Claude: todas as {len(keys)} chave(s) falharam — {errors[-1] if errors else 'sem resposta'}"
            )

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

    def list_models(self) -> list[str]:
        ids = super().list_models()
        if _setting("OPENROUTER_ONLY_FREE", default="") == "1":
            ids = [i for i in ids if i.endswith(":free")]
        return ids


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
        self.api_keys = []


class NvidiaProvider(OpenAICompatProvider):
    """NVIDIA NIM — APIs de modelos open-source via build.nvidia.com."""

    name = "nvidia"
    label = "NVIDIA NIM"
    base_url = "https://integrate.api.nvidia.com/v1"
    api_key_setting = "NVIDIA_API_KEY"
    env_key = "NVIDIA_API_KEY"
    model_setting = "NVIDIA_MODEL"
    default_model = "meta/llama-3.3-70b-instruct"


PROVIDERS = {
    "claude": ClaudeProvider,
    "groq": GroqLLMProvider,
    "openrouter": OpenRouterProvider,
    "openai": OpenAIProvider,
    "nvidia": NvidiaProvider,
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

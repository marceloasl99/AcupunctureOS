"""Normalização de containers/MIME de áudio cross-browser.

Garante extensão e Content-Type compatíveis com Whisper local (PyAV/FFmpeg)
e Groq Whisper independentemente do navegador (Chrome, Safari, Firefox, Edge
em macOS, Windows ou mobile).
"""

_MIME_TO_EXT = {
    "audio/webm": "webm",
    "video/webm": "webm",
    "audio/ogg": "ogg",
    "application/ogg": "ogg",
    "audio/opus": "ogg",
    "audio/mp4": "m4a",
    "audio/x-m4a": "m4a",
    "audio/m4a": "m4a",
    "audio/aac": "aac",
    "audio/x-aac": "aac",
    "video/mp4": "m4a",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/wave": "wav",
    "audio/vnd.wave": "wav",
    "audio/mpeg": "mp3",
    "audio/mp3": "mp3",
    "audio/flac": "flac",
    "audio/x-flac": "flac",
    "audio/amr": "amr",
    "audio/3gpp": "3gp",
}

_EXT_TO_MIME = {
    "webm": "audio/webm",
    "ogg": "audio/ogg",
    "opus": "audio/ogg",
    "m4a": "audio/mp4",
    "mp4": "audio/mp4",
    "aac": "audio/aac",
    "wav": "audio/wav",
    "mp3": "audio/mpeg",
    "flac": "audio/flac",
    "amr": "audio/amr",
    "3gp": "audio/3gpp",
}


def limpar_mime(content_type: str) -> str:
    """Remove parâmetros como ';codecs=opus' do Content-Type."""
    return (content_type or "").split(";", 1)[0].strip().lower()


def _detectar_por_magic(raw: bytes) -> tuple[str, str] | None:
    if not raw or len(raw) < 4:
        return None
    if len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WAVE":
        return ("wav", "audio/wav")
    if raw[:4] == b"OggS":
        return ("ogg", "audio/ogg")
    if raw[:4] == b"\x1a\x45\xdf\xa3":
        return ("webm", "audio/webm")
    if len(raw) >= 8 and raw[4:8] == b"ftyp":
        return ("m4a", "audio/mp4")
    if raw[:4] == b"fLaC":
        return ("flac", "audio/flac")
    if raw[:3] == b"ID3":
        return ("mp3", "audio/mpeg")
    if raw[:6] == b"#!AMR\n" or raw[:9] == b"#!AMR-WB\n":
        return ("amr", "audio/amr")
    # ADTS AAC syncword (0xFFF0) vs MPEG Layer III syncword (0xFFE0)
    if raw[0] == 0xFF and (raw[1] & 0xF6) == 0xF0:
        return ("aac", "audio/aac")
    if raw[0] == 0xFF and (raw[1] & 0xE0) == 0xE0:
        return ("mp3", "audio/mpeg")
    return None


def normalizar_audio(raw: bytes, filename: str = "", content_type: str = "") -> tuple[str, str]:
    """Retorna (extensao, content_type_limpo) coerentes com os bytes reais."""
    detectado = _detectar_por_magic(raw)
    if detectado:
        return detectado

    mime = limpar_mime(content_type)
    ext = ""
    if filename and "." in filename:
        ext = filename.rsplit(".", 1)[-1].strip().lower()

    if ext in _EXT_TO_MIME:
        return (ext, _EXT_TO_MIME[ext])
    if mime in _MIME_TO_EXT:
        norm_ext = _MIME_TO_EXT[mime]
        return (norm_ext, _EXT_TO_MIME[norm_ext])
    return ("webm", "audio/webm")

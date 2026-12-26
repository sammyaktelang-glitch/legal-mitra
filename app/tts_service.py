"""Text-to-Speech (TTS) audio service using gTTS with bounded in-memory caching."""

from __future__ import annotations

import io
import logging
from functools import lru_cache

from gtts import gTTS

from app.translator import SUPPORTED_LANGUAGES, normalize_lang

logger = logging.getLogger(__name__)


@lru_cache(maxsize=128)
def synthesize_speech_mp3(text: str, lang: str = "en") -> bytes:
    """Generate MP3 audio bytes for the given text in the selected regional language."""
    clean = " ".join((text or "").split())
    if not clean:
        raise ValueError("Text for speech synthesis cannot be empty.")

    # Keep spoken clips concise and responsive for low-bandwidth users.
    truncated = clean[:1200]
    code = normalize_lang(lang)
    tts_lang = SUPPORTED_LANGUAGES[code]["tts_code"]

    buffer = io.BytesIO()
    tts = gTTS(text=truncated, lang=tts_lang, slow=False)
    tts.write_to_fp(buffer)
    buffer.seek(0)
    return buffer.read()

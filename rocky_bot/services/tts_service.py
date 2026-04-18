"""TTS 100% gratis usando edge-tts (Microsoft Edge Read Aloud)."""
from __future__ import annotations

import logging

import edge_tts

from rocky_bot.config import get_settings

logger = logging.getLogger(__name__)


class TTSService:
    """Sintetiza voz con edge-tts (sin API key, voces naturales en español)."""

    def __init__(self) -> None:
        settings = get_settings()
        self._voice = settings.tts_voice
        self._rate = settings.tts_rate
        self._pitch = settings.tts_pitch

    async def synthesize_speech(self, text: str, voice: str | None = None) -> bytes:
        """Retorna los bytes del audio en formato MP3 (Telegram lo acepta para voice notes)."""
        voice_name = voice or self._voice
        communicate = edge_tts.Communicate(
            text=text,
            voice=voice_name,
            rate=self._rate,
            pitch=self._pitch,
        )
        audio = bytearray()
        try:
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio.extend(chunk["data"])
        except Exception as exc:
            logger.exception("Error al sintetizar voz con edge-tts: %s", exc)
            raise RuntimeError("No se pudo sintetizar el audio.") from exc

        if not audio:
            raise RuntimeError("edge-tts devolvió audio vacío.")
        return bytes(audio)

    @staticmethod
    async def list_spanish_voices() -> list[str]:
        """Utilidad para listar voces disponibles en español."""
        voices = await edge_tts.list_voices()
        return [v["ShortName"] for v in voices if v["Locale"].startswith("es-")]

"""Comando /voz: convierte texto a audio con edge-tts."""
from __future__ import annotations

import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import BufferedInputFile, Message

from rocky_bot.services.tts_service import TTSService

logger = logging.getLogger(__name__)

router = Router(name="voice")


@router.message(Command("voz"))
async def voice_command(message: Message, tts_service: TTSService) -> None:
    # Texto a hablar: o respondiendo a un mensaje, o como argumento
    text_to_speak = ""
    if message.reply_to_message and message.reply_to_message.text:
        text_to_speak = message.reply_to_message.text
    elif message.text:
        parts = message.text.split(maxsplit=1)
        if len(parts) > 1:
            text_to_speak = parts[1].strip()

    if not text_to_speak:
        await message.answer(
            "¡Ey campeón! Usa /voz respondiendo a un mensaje, o escribe "
            "`/voz tu texto aquí` para que lo lea."
        )
        return

    # Límite razonable para no spamear edge-tts
    if len(text_to_speak) > 1500:
        text_to_speak = text_to_speak[:1500] + "..."

    try:
        audio_bytes = await tts_service.synthesize_speech(text_to_speak)
        if not audio_bytes:
            raise RuntimeError("TTS devolvió audio vacío")
        await message.answer_voice(
            BufferedInputFile(audio_bytes, filename="rocky_voice.mp3")
        )
    except Exception as exc:
        logger.exception("Error generando voz: %s", exc)
        await message.answer(
            "¡Uhm, mis cuerdas vocales están oxidadas, slugger! No pude generar la voz."
        )

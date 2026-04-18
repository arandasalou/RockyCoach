"""Manejador genérico: cualquier texto que no sea un comando va al LLM."""
from __future__ import annotations

import logging
import re

from aiogram import F, Router
from aiogram.types import BufferedInputFile, Message

from rocky_bot.services.llm_service import LLMService
from rocky_bot.services.tts_service import TTSService
from rocky_bot.services.user_profile import UserProfileService

logger = logging.getLogger(__name__)

router = Router(name="generic")

_MOTIVATIONAL_KEYWORDS = (
    "campeón", "campeon", "slugger", "no te rindas", "vamos",
    "fuego", "tú puedes", "tu puedes", "excusas", "victoria",
    "lucha", "ganar", "garra", "corazón", "corazon",
)


def _is_strong_motivational(text: str) -> bool:
    text_lower = text.lower()
    if any(kw in text_lower for kw in _MOTIVATIONAL_KEYWORDS):
        return True
    # Signos fuertes o mayúsculas sostenidas
    if re.search(r"!{2,}|\?{2,}|[A-ZÁÉÍÓÚÑ]{4,}", text):
        return True
    return False


@router.message(F.text & ~F.text.startswith("/"))
async def handle_generic_message(
    message: Message,
    llm_service: LLMService,
    tts_service: TTSService,
    user_profile_service: UserProfileService,
) -> None:
    if not message.from_user or not message.text:
        return
    user_id = message.from_user.id
    user_profile = await user_profile_service.get_user_profile(user_id)

    if not user_profile or not user_profile.get("profile_summary"):
        await message.answer(
            "¡Ey, campeón! Aún no te conozco. Usa /start para crear tu perfil."
        )
        return

    chat_history = [
        {"role": "system", "content": user_profile["profile_summary"]},
    ]

    try:
        response = await llm_service.get_rocky_response(
            message.text, user_profile, chat_history
        )
        await message.answer(response)

        if _is_strong_motivational(response):
            try:
                audio = await tts_service.synthesize_speech(response)
                if audio:
                    await message.answer_voice(
                        BufferedInputFile(audio, filename="rocky_motivation.mp3")
                    )
            except Exception as exc:
                logger.warning("Fallo TTS motivacional (no crítico): %s", exc)
    except Exception as exc:
        logger.exception("Error en handler genérico: %s", exc)
        await message.answer(
            "¡Uhm, mis circuitos están echando humo, slugger! Inténtalo en un momento."
        )

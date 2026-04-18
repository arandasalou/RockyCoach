"""Comando /nutricion: consejo de nutrición personalizado."""
from __future__ import annotations

import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from rocky_bot.services.llm_service import LLMService
from rocky_bot.services.user_profile import UserProfileService

logger = logging.getLogger(__name__)

router = Router(name="nutrition")


@router.message(Command("nutricion"))
async def nutrition_command(
    message: Message,
    llm_service: LLMService,
    user_profile_service: UserProfileService,
) -> None:
    if not message.from_user:
        return
    user_id = message.from_user.id
    profile = await user_profile_service.get_user_profile(user_id)
    if not profile or not profile.get("profile_summary"):
        await message.answer(
            "¡Ey campeón! Aún no te conozco. Usa /start para crear tu perfil."
        )
        return

    objectives = profile.get("objectives") or {}
    nutrition_info = objectives.get("nutrition", "no especificada")
    first_name = profile.get("first_name") or "campeón"
    prompt = (
        f"El usuario {first_name} pide un consejo de nutrición. "
        f"Su información actual: {nutrition_info}. "
        "Dale un consejo corto, práctico y motivador estilo Rocky. "
        "Enumera 3 acciones concretas para hoy."
    )

    try:
        response = await llm_service.get_rocky_response(prompt, profile)
        await message.answer(response)
    except Exception as exc:
        logger.exception("Error en /nutricion: %s", exc)
        await message.answer(
            "¡Uhm, se me desordenó el plato, slugger! Inténtalo de nuevo."
        )

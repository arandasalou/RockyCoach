"""Comando /finanzas: consejo financiero personalizado."""
from __future__ import annotations

import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from rocky_bot.services.data_integration_service import DataIntegrationService
from rocky_bot.services.llm_service import LLMService
from rocky_bot.services.user_profile import UserProfileService

logger = logging.getLogger(__name__)

router = Router(name="finances")


@router.message(Command("finanzas"))
async def finances_command(
    message: Message,
    llm_service: LLMService,
    user_profile_service: UserProfileService,
    data_integration_service: DataIntegrationService,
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
    finances_info = objectives.get("finances", "no especificadas")
    first_name = profile.get("first_name") or "campeón"
    advice_base = await data_integration_service.get_financial_advice(profile)

    prompt = (
        f"El usuario {first_name} pide consejo financiero. "
        f"Su situación: {finances_info}. "
        f"Base para tu consejo:\n{advice_base}\n\n"
        "Devuélvelo en formato Rocky: directo, con 3 pasos accionables para esta semana."
    )

    try:
        response = await llm_service.get_rocky_response(prompt, profile)
        await message.answer(response)
    except Exception as exc:
        logger.exception("Error en /finanzas: %s", exc)
        await message.answer(
            "¡Uhm, mis números están en la lona, slugger! Inténtalo otra vez."
        )

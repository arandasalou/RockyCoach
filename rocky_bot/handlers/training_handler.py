"""Comando /entreno: genera rutina motivacional del día."""
from __future__ import annotations

import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from rocky_bot.services.data_integration_service import DataIntegrationService
from rocky_bot.services.google_fit_service import GoogleFitService
from rocky_bot.services.llm_service import LLMService
from rocky_bot.services.user_profile import UserProfileService

logger = logging.getLogger(__name__)

router = Router(name="training")


@router.message(Command("entreno"))
async def training_command(
    message: Message,
    llm_service: LLMService,
    user_profile_service: UserProfileService,
    google_fit_service: GoogleFitService,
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

    fit_summary = await google_fit_service.get_daily_activity_summary(user_id)
    base_program = await data_integration_service.get_physical_training_program(profile)

    fit_line = (
        f"Su actividad reciente según Google Fit: {fit_summary}. "
        if fit_summary
        else ""
    )
    first_name = profile.get("first_name") or "campeón"
    prompt = (
        f"El usuario {first_name} ha pedido su entrenamiento del día. "
        f"{fit_line}"
        f"Sugerencia base: {base_program} "
        "Genera un mensaje corto, enérgico y motivador estilo Rocky, con la rutina clara "
        "y una frase final que encienda la mecha."
    )

    try:
        response = await llm_service.get_rocky_response(prompt, profile)
        await message.answer(response)
    except Exception as exc:
        logger.exception("Error en /entreno: %s", exc)
        await message.answer(
            "¡Uhm, mi rutina se cayó a la lona, slugger! Inténtalo otra vez."
        )

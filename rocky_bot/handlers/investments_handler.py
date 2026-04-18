"""Comando /inversiones: ideas de inversión (incluye oportunidades Polymarket)."""
from __future__ import annotations

import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from rocky_bot.services.data_integration_service import DataIntegrationService
from rocky_bot.services.llm_service import LLMService
from rocky_bot.services.polymarket_service import PolymarketService
from rocky_bot.services.user_profile import UserProfileService

logger = logging.getLogger(__name__)

router = Router(name="investments")


@router.message(Command("inversiones"))
async def investments_command(
    message: Message,
    llm_service: LLMService,
    user_profile_service: UserProfileService,
    data_integration_service: DataIntegrationService,
    polymarket_service: PolymarketService,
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

    first_name = profile.get("first_name") or "campeón"
    risk = profile.get("risk_tolerance") or "moderada"
    opportunity = await polymarket_service.get_investment_opportunity()

    prompt = (
        f"El usuario {first_name} pide consejo de inversiones. "
        f"Tolerancia al riesgo: {risk}. "
        f"Oportunidad detectada:\n{opportunity}\n\n"
        "Recuerda avisar que NO es asesoramiento financiero. "
        "Devuelve en formato Rocky: breve, con 2-3 pasos prácticos y un disclaimer claro."
    )

    try:
        response = await llm_service.get_rocky_response(prompt, profile)
        await message.answer(response)
    except Exception as exc:
        logger.exception("Error en /inversiones: %s", exc)
        await message.answer(
            "¡Uhm, mi consejero de inversiones está KO, slugger! Inténtalo otra vez."
        )

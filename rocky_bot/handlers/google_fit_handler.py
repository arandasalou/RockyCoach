"""Comando /conectar_fit: genera URL OAuth de Google Fit (si está habilitado)."""
from __future__ import annotations

import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from rocky_bot.services.google_fit_service import GoogleFitService

logger = logging.getLogger(__name__)

router = Router(name="google_fit")


@router.message(Command("conectar_fit"))
async def connect_fit_command(
    message: Message,
    google_fit_service: GoogleFitService,
) -> None:
    if not message.from_user:
        return
    if not google_fit_service.enabled:
        await message.answer(
            "Google Fit no está habilitado en esta instancia del bot, campeón. "
            "Pero tranquilo, aún puedo entrenarte con /entreno."
        )
        return

    user_id = message.from_user.id
    try:
        auth_url = await google_fit_service.get_auth_url(user_id)
        await message.answer(
            "¡Ey campeón! Para que siga tus pasos, conecta tu Google Fit:\n\n"
            f"{auth_url}\n\n"
            "Es rápido y seguro. Cuando lo autorices, yo me encargo del resto."
        )
    except Exception as exc:
        logger.exception(
            "Error generando URL Google Fit para user %s: %s", user_id, exc
        )
        await message.answer(
            "¡Uhm, la conexión con Google Fit está en la lona, slugger! Prueba más tarde."
        )

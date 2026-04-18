"""Comando /noticias [categoría]: últimos titulares vía RSS."""
from __future__ import annotations

import logging

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from rocky_bot.services.data_integration_service import DataIntegrationService
from rocky_bot.services.data_sources import NEWS_RSS_SOURCES

logger = logging.getLogger(__name__)

router = Router(name="news")

_VALID_CATEGORIES = set(NEWS_RSS_SOURCES.keys())


@router.message(Command("noticias"))
async def news_command(
    message: Message,
    command: CommandObject,
    data_integration_service: DataIntegrationService,
) -> None:
    category = "general"
    if command.args:
        arg = command.args.strip().lower().split()[0]
        if arg in _VALID_CATEGORIES:
            category = arg
        else:
            categorias = ", ".join(sorted(_VALID_CATEGORIES))
            await message.answer(
                f"Categoría '{arg}' no disponible, campeón. Usa una de: {categorias}."
            )
            return

    try:
        headlines = await data_integration_service.get_latest_news(
            category=category, limit=5
        )
        if not headlines:
            await message.answer("No encontré titulares, slugger. Inténtalo luego.")
            return
        body = "\n".join(f"- {h}" for h in headlines)
        await message.answer(
            f"¡Ey campeón! Últimos titulares ({category}):\n\n{body}"
        )
    except Exception as exc:
        logger.exception("Error en /noticias: %s", exc)
        await message.answer(
            "¡Uhm, no pude traer las noticias, slugger! Pero no te rindas."
        )

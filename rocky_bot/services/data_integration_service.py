"""Integra fuentes externas (noticias, training, mindset, finanzas)."""
from __future__ import annotations

import logging
from typing import Any

from rocky_bot.services.polymarket_service import PolymarketService
from rocky_bot.utils.web_scraper import WebScraper

logger = logging.getLogger(__name__)


class DataIntegrationService:
    def __init__(
        self,
        polymarket_service: PolymarketService,
        web_scraper: WebScraper,
    ) -> None:
        self.polymarket_service = polymarket_service
        self.web_scraper = web_scraper

    async def get_physical_training_program(
        self,
        user_profile: dict[str, Any],
        equipment: list[str] | None = None,
    ) -> str:
        objectives = user_profile.get("objectives") or {}
        level = objectives.get("fitness_level", "principiante")
        goal = objectives.get("fitness_goals", "estar en forma")
        name = user_profile.get("first_name") or "campeón"
        return (
            f"Nivel {level}, objetivo {goal}. {name}, rutina para hoy: "
            "calentamiento 5 min, 3x10 sentadillas, 3x8 flexiones, 3x30s plancha, "
            "5 min cardio final. Cada repetición cuenta."
        )

    async def get_mindset_exercise(self) -> str:
        return (
            "Ejercicio mental: dedica 5 minutos a visualizar tu próxima victoria. "
            "Cierra los ojos, siente el esfuerzo y el triunfo. La mente es tu músculo más fuerte."
        )

    async def get_financial_advice(self, user_profile: dict[str, Any]) -> str:
        risk = user_profile.get("risk_tolerance") or "moderada"
        polymarket_tip = await self.polymarket_service.get_investment_opportunity()
        return (
            f"Con tolerancia al riesgo {risk}: revisa tus gastos del mes, "
            "apártate al menos un 10% para ahorro y piensa en el largo plazo.\n\n"
            f"{polymarket_tip}"
        )

    async def get_latest_news(
        self, category: str = "general", limit: int = 3
    ) -> list[str]:
        return await self.web_scraper.scrape_headlines(category=category, limit=limit)

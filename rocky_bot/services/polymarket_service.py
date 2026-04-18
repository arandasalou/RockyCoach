"""Cliente async de Polymarket Gamma API."""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any

import httpx

from rocky_bot.services.data_sources import POLYMARKET_GAMMA_API_BASE_URL

logger = logging.getLogger(__name__)


class PolymarketService:
    def __init__(self, client: httpx.AsyncClient | None = None) -> None:
        self._client = client or httpx.AsyncClient(timeout=10.0)
        self._owns_client = client is None

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def get_markets(
        self, active: bool = True, closed: bool = False, limit: int = 100
    ) -> list[dict[str, Any]]:
        url = f"{POLYMARKET_GAMMA_API_BASE_URL}/markets"
        params = {
            "active": str(active).lower(),
            "closed": str(closed).lower(),
            "limit": str(limit),
        }
        try:
            resp = await self._client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
            if isinstance(data, list):
                return data
            if isinstance(data, dict):
                return data.get("markets", []) or []
            return []
        except httpx.HTTPError as exc:
            logger.warning("Error al consultar Polymarket: %s", exc)
            return []

    @staticmethod
    def _parse_list(value: Any) -> list[Any]:
        if isinstance(value, list):
            return value
        if isinstance(value, str):
            try:
                parsed = json.loads(value)
                return parsed if isinstance(parsed, list) else []
            except (ValueError, TypeError):
                return []
        return []

    async def get_investment_opportunity(
        self, stake: float = 50.0, min_yield_percentage: float = 25.0
    ) -> str:
        markets = await self.get_markets(active=True, closed=False, limit=200)
        if not markets:
            return "No se encontraron mercados activos en Polymarket hoy, slugger."

        now = datetime.now(timezone.utc)
        opportunities: list[dict[str, Any]] = []

        for market in markets:
            end_date_raw = market.get("endDate") or market.get("end_date")
            if not end_date_raw:
                continue
            try:
                end_date = datetime.fromisoformat(end_date_raw.replace("Z", "+00:00"))
            except (ValueError, TypeError):
                continue
            if end_date < now:
                continue

            outcome_prices = self._parse_list(market.get("outcomePrices"))
            outcomes = self._parse_list(market.get("outcomes"))
            if not outcome_prices or not outcomes:
                continue

            for idx, price_str in enumerate(outcome_prices):
                try:
                    price = float(price_str)
                except (TypeError, ValueError):
                    continue
                if not 0 < price < 1:
                    continue
                potential_yield = (1 / price - 1) * 100
                if potential_yield < min_yield_percentage:
                    continue
                outcome_name = outcomes[idx] if idx < len(outcomes) else f"#{idx}"
                opportunities.append(
                    {
                        "title": market.get("question", "sin título"),
                        "outcome": outcome_name,
                        "price": price,
                        "yield_pct": potential_yield,
                        "end_date": end_date,
                        "url": f"https://polymarket.com/event/{market.get('slug', '')}",
                    }
                )

        if not opportunities:
            return (
                "No encontré oportunidades en Polymarket con el rendimiento que pides hoy, slugger. "
                "Mañana volvemos a entrenar."
            )

        opportunities.sort(key=lambda o: o["yield_pct"], reverse=True)
        best = opportunities[0]
        time_left = best["end_date"] - now

        return (
            "Oportunidad de inversión en Polymarket:\n\n"
            f"Mercado: {best['title']}\n"
            f"Resultado: {best['outcome']}\n"
            f"Precio actual: {best['price']:.2f}\n"
            f"Rendimiento potencial: {best['yield_pct']:.1f}% sobre {stake:.0f} EUR\n"
            f"Cierra en: {time_left.days} días\n"
            f"Enlace: {best['url']}\n\n"
            "No es consejo financiero. Úsalo como información para tus propias decisiones."
        )

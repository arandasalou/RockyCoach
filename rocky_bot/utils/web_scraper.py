"""Scraper de titulares vía RSS con cliente httpx compartido y caché TTL."""
from __future__ import annotations

import logging
import time
import xml.etree.ElementTree as ET
from typing import Any

import httpx

from rocky_bot.services.data_sources import NEWS_RSS_SOURCES

logger = logging.getLogger(__name__)

_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) RockyCoachBot/1.0"
)
_CACHE_TTL_SECONDS = 15 * 60  # 15 min


class WebScraper:
    def __init__(self, client: httpx.AsyncClient | None = None) -> None:
        self._client = client or httpx.AsyncClient(
            timeout=10.0,
            headers={"User-Agent": _USER_AGENT},
            follow_redirects=True,
        )
        self._owns_client = client is None
        self._cache: dict[str, tuple[float, list[str]]] = {}

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def _fetch(self, url: str) -> str | None:
        try:
            resp = await self._client.get(url)
            resp.raise_for_status()
            return resp.text
        except httpx.HTTPError as exc:
            logger.warning("Error al descargar %s: %s", url, exc)
            return None

    @staticmethod
    def _parse_rss(xml_text: str, limit: int) -> list[str]:
        headlines: list[str] = []
        try:
            root = ET.fromstring(xml_text)
        except ET.ParseError as exc:
            logger.warning("RSS inválido: %s", exc)
            return []
        # Formato RSS 2.0: rss/channel/item/title
        for item in root.iter("item"):
            title_el = item.find("title")
            if title_el is not None and title_el.text:
                headlines.append(title_el.text.strip())
                if len(headlines) >= limit:
                    return headlines
        # Fallback Atom: feed/entry/title
        if not headlines:
            ns = "{http://www.w3.org/2005/Atom}"
            for entry in root.iter(f"{ns}entry"):
                title_el = entry.find(f"{ns}title")
                if title_el is not None and title_el.text:
                    headlines.append(title_el.text.strip())
                    if len(headlines) >= limit:
                        return headlines
        return headlines

    async def scrape_headlines(
        self, category: str = "general", limit: int = 3
    ) -> list[str]:
        url = NEWS_RSS_SOURCES.get(category) or NEWS_RSS_SOURCES["general"]
        now = time.time()
        cached = self._cache.get(url)
        if cached and now - cached[0] < _CACHE_TTL_SECONDS:
            return cached[1][:limit]

        xml_text = await self._fetch(url)
        if not xml_text:
            return [f"No pude obtener noticias ({category}) ahora, slugger."]

        headlines = self._parse_rss(xml_text, limit * 2)
        if not headlines:
            return [f"No encontré titulares en {category}, campeón."]

        self._cache[url] = (now, headlines)
        return headlines[:limit]

"""Fuentes de datos externas."""
from __future__ import annotations

POLYMARKET_GAMMA_API_BASE_URL = "https://gamma-api.polymarket.com"

# Feeds RSS (más robustos que el scraping HTML genérico)
NEWS_RSS_SOURCES: dict[str, str] = {
    "tecnologia": "https://www.xataka.com/feedburner.xml",
    "finanzas": "https://e00-expansion.uecdn.es/rss/portada.xml",
    "deportes": "https://as.com/rss/tags/ultimas_noticias.xml",
    "general": "https://e00-elmundo.uecdn.es/elmundo/rss/portada.xml",
}

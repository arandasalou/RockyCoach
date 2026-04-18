"""Routers públicos del bot."""
from rocky_bot.handlers.start_handler import router as start_router
from rocky_bot.handlers.voice_handler import router as voice_router
from rocky_bot.handlers.training_handler import router as training_router
from rocky_bot.handlers.nutrition_handler import router as nutrition_router
from rocky_bot.handlers.finances_handler import router as finances_router
from rocky_bot.handlers.investments_handler import router as investments_router
from rocky_bot.handlers.google_fit_handler import router as google_fit_router
from rocky_bot.handlers.news_handler import router as news_router
from rocky_bot.handlers.generic_message_handler import router as generic_router

# Orden importante: los routers con comandos deben ir antes que el genérico
ALL_ROUTERS = [
    start_router,
    voice_router,
    training_router,
    nutrition_router,
    finances_router,
    investments_router,
    google_fit_router,
    news_router,
    generic_router,  # siempre al final (captura texto libre)
]

__all__ = ["ALL_ROUTERS"]

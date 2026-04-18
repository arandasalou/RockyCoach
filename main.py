"""Punto de entrada del bot RockyCoach (modo long polling).

Arranca el bot de Telegram, cablea dependencias y programa el resumen diario.
Opcionalmente levanta un servidor HTTP lateral para el callback OAuth de Google Fit.
"""
from __future__ import annotations

import asyncio
import logging
import signal
from typing import Any

import httpx
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from rocky_bot.config import get_settings
from rocky_bot.handlers import ALL_ROUTERS
from rocky_bot.services.data_integration_service import DataIntegrationService
from rocky_bot.services.google_fit_service import GoogleFitService
from rocky_bot.services.llm_service import LLMService
from rocky_bot.services.polymarket_service import PolymarketService
from rocky_bot.services.scheduler_service import SchedulerService
from rocky_bot.services.tts_service import TTSService
from rocky_bot.services.user_profile import UserProfileService
from rocky_bot.utils.web_scraper import WebScraper

logger = logging.getLogger(__name__)


def _configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    # Silenciar loggers ruidosos
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("apscheduler").setLevel(logging.WARNING)


async def _build_daily_summary_callback(
    bot: Bot,
    llm_service: LLMService,
    user_profile_service: UserProfileService,
    google_fit_service: GoogleFitService,
    data_integration_service: DataIntegrationService,
):
    """Retorna una coroutine que genera y envía el resumen diario a un usuario."""

    async def send_daily_summary(user_id: int) -> None:
        profile = await user_profile_service.get_user_profile(user_id)
        if not profile or not profile.get("profile_summary"):
            logger.info("Sin perfil completo para user %s, salto resumen diario", user_id)
            return

        fit_data = await google_fit_service.get_daily_activity_summary(user_id)
        try:
            headlines = await data_integration_service.get_latest_news(
                category="general", limit=3
            )
        except Exception:  # noqa: BLE001
            headlines = []
        news_text = "\n".join(f"- {h}" for h in headlines) if headlines else "—"

        training = await data_integration_service.get_physical_training_program(profile)
        mindset = await data_integration_service.get_mindset_exercise()
        finances = await data_integration_service.get_financial_advice(profile)

        fit_line = f"Actividad Google Fit: {fit_data}. " if fit_data else ""
        first_name = profile.get("first_name") or "campeón"
        prompt = (
            f"Resumen diario para {first_name}. "
            f"{fit_line}"
            f"Entrenamiento sugerido: {training} "
            f"Ejercicio mental: {mindset} "
            f"Consejo financiero: {finances} "
            f"Titulares: {news_text} "
            "Dame un mensaje motivador corto estilo Rocky, con estructura clara y una frase final que encienda la mecha."
        )

        try:
            text = await llm_service.get_rocky_response(prompt, profile)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Error generando resumen diario para %s: %s", user_id, exc)
            text = (
                "¡Ey campeón! Hoy el resumen está en la lona, ¡pero no te rindas! "
                "Sal ahí y da tu mejor golpe."
            )
        try:
            await bot.send_message(user_id, text)
            logger.info("Resumen diario enviado a %s", user_id)
        except Exception as exc:  # noqa: BLE001
            logger.warning("No se pudo enviar resumen a %s: %s", user_id, exc)

    return send_daily_summary


async def _schedule_daily_summaries(
    scheduler: SchedulerService,
    user_profile_service: UserProfileService,
    callback,
    default_hour: int,
) -> None:
    users = await user_profile_service.list_users_with_profile()
    if not users:
        logger.info("No hay usuarios con perfil; nada que programar hoy.")
        return
    for u in users:
        hour = u.get("daily_summary_hour") or default_hour
        scheduler.add_daily_summary_job(
            user_id=int(u["user_id"]),
            callback=callback,
            hour=int(hour),
            minute=0,
        )


async def _maybe_start_oauth_server(
    google_fit_service: GoogleFitService,
) -> Any | None:
    """Levanta un pequeño aiohttp server solo si Google Fit está habilitado."""
    if not google_fit_service.enabled:
        return None
    try:
        from aiohttp import web
    except ImportError:
        logger.warning("aiohttp no disponible; callback OAuth deshabilitado")
        return None

    async def oauth_callback(request):
        code = request.query.get("code")
        state = request.query.get("state")
        if not code or not state:
            return web.Response(
                text="Faltan parámetros de OAuth.", status=400
            )
        try:
            user_id = await google_fit_service.exchange_code_for_token(code, state)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Error en OAuth Google Fit: %s", exc)
            return web.Response(
                text="Error procesando el callback, slugger.", status=500
            )
        if user_id:
            return web.Response(
                text="¡Conexión con Google Fit exitosa, campeón! Puedes volver a Telegram."
            )
        return web.Response(
            text="No pude verificar la conexión, inténtalo de nuevo.", status=400
        )

    app = web.Application()
    app.router.add_get("/callback", oauth_callback)
    app.router.add_get("/health", lambda _r: web.Response(text="ok"))

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", 8080)
    await site.start()
    logger.info("Servidor OAuth escuchando en :8080")
    return runner


async def main() -> None:
    settings = get_settings()
    _configure_logging(settings.log_level)
    logger.info("Arrancando RockyCoach (long polling)...")

    # HTTP compartido para scrapers externos
    shared_http = httpx.AsyncClient(
        timeout=10.0,
        headers={"User-Agent": "RockyCoachBot/1.0"},
        follow_redirects=True,
    )

    # Servicios
    llm_service = LLMService()
    tts_service = TTSService()
    user_profile_service = UserProfileService(db_path=settings.db_path)
    await user_profile_service.init()

    google_fit_service = GoogleFitService(user_profile_service)
    polymarket_service = PolymarketService(client=shared_http)
    web_scraper = WebScraper(client=shared_http)
    data_integration_service = DataIntegrationService(
        polymarket_service=polymarket_service,
        web_scraper=web_scraper,
    )

    scheduler = SchedulerService(timezone=settings.daily_summary_timezone)

    # Bot
    bot = Bot(
        token=settings.telegram_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())
    for router in ALL_ROUTERS:
        dp.include_router(router)

    # Inyección de dependencias (aiogram resuelve por nombre de parámetro)
    deps: dict[str, Any] = {
        "llm_service": llm_service,
        "tts_service": tts_service,
        "user_profile_service": user_profile_service,
        "google_fit_service": google_fit_service,
        "polymarket_service": polymarket_service,
        "web_scraper": web_scraper,
        "data_integration_service": data_integration_service,
        "scheduler_service": scheduler,
    }

    # Programación de resúmenes diarios
    daily_cb = await _build_daily_summary_callback(
        bot=bot,
        llm_service=llm_service,
        user_profile_service=user_profile_service,
        google_fit_service=google_fit_service,
        data_integration_service=data_integration_service,
    )
    await _schedule_daily_summaries(
        scheduler, user_profile_service, daily_cb, settings.daily_summary_hour
    )
    scheduler.start()

    oauth_runner = await _maybe_start_oauth_server(google_fit_service)

    # Limpieza y shutdown graceful
    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()

    def _request_stop(*_: Any) -> None:
        logger.info("Señal recibida, cerrando...")
        stop_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _request_stop)
        except NotImplementedError:
            # Windows: signal handlers limitados; se omite
            pass

    # Arrancamos polling como task para poder cancelarlo con la señal
    polling_task = asyncio.create_task(
        dp.start_polling(bot, **deps, handle_signals=False)
    )

    logger.info("Bot listo. Esperando mensajes vía long polling...")

    done, pending = await asyncio.wait(
        {polling_task, asyncio.create_task(stop_event.wait())},
        return_when=asyncio.FIRST_COMPLETED,
    )

    # Cancelar lo pendiente
    for task in pending:
        task.cancel()
        try:
            await task
        except (asyncio.CancelledError, Exception):
            pass

    logger.info("Deteniendo servicios...")
    try:
        await dp.stop_polling()
    except Exception:  # noqa: BLE001
        pass
    scheduler.shutdown()
    try:
        await bot.session.close()
    except Exception:  # noqa: BLE001
        pass
    try:
        await shared_http.aclose()
    except Exception:  # noqa: BLE001
        pass
    if oauth_runner is not None:
        try:
            await oauth_runner.cleanup()
        except Exception:  # noqa: BLE001
            pass

    logger.info("RockyCoach detenido limpiamente.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass

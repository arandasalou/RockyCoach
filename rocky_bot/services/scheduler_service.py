"""Scheduler de tareas diarias basado en APScheduler (async)."""
from __future__ import annotations

import logging
from typing import Awaitable, Callable

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

logger = logging.getLogger(__name__)


class SchedulerService:
    """Wrapper fino sobre AsyncIOScheduler.

    No arranca el scheduler en __init__ para facilitar tests; llamar a `start()` desde main.
    """

    def __init__(self, timezone: str = "Europe/Madrid") -> None:
        self.scheduler = AsyncIOScheduler(timezone=timezone)

    def start(self) -> None:
        if not self.scheduler.running:
            self.scheduler.start()
            logger.info("Scheduler iniciado")

    def add_daily_summary_job(
        self,
        user_id: int,
        callback: Callable[[int], Awaitable[None]],
        hour: int = 9,
        minute: int = 0,
    ) -> None:
        """Añade o reemplaza la tarea diaria de un usuario."""
        job_id = f"daily_summary_{user_id}"
        self.scheduler.add_job(
            callback,
            CronTrigger(hour=hour, minute=minute),
            args=[user_id],
            id=job_id,
            name=f"Resumen diario para {user_id}",
            replace_existing=True,
        )
        logger.info("Job %s programado a las %02d:%02d", job_id, hour, minute)

    def remove_job(self, job_id: str) -> None:
        if self.scheduler.get_job(job_id):
            self.scheduler.remove_job(job_id)
            logger.info("Job %s eliminado", job_id)

    def shutdown(self) -> None:
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
            logger.info("Scheduler detenido")

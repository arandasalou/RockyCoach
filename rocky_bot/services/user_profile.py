"""Servicio de perfiles de usuario con aiosqlite (async) y WAL."""
from __future__ import annotations

import json
import logging
from typing import Any

import aiosqlite

logger = logging.getLogger(__name__)

ALLOWED_FIELDS = {
    "username",
    "first_name",
    "last_name",
    "profile_summary",
    "objectives",
    "risk_tolerance",
    "voice_id",
    "google_oauth_state",
    "google_credentials",
    "daily_summary_hour",
}
JSON_FIELDS = {"objectives", "risk_tolerance"}


class UserProfileService:
    """Repositorio async de perfiles de usuario."""

    def __init__(self, db_path: str = "rockycoach.db") -> None:
        self.db_path = db_path

    async def init(self) -> None:
        """Crea la tabla y habilita WAL. Llamar una vez al arrancar."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("PRAGMA journal_mode=WAL;")
            await db.execute("PRAGMA synchronous=NORMAL;")
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    last_name TEXT,
                    profile_summary TEXT,
                    objectives TEXT,
                    risk_tolerance TEXT,
                    voice_id TEXT,
                    google_oauth_state TEXT,
                    google_credentials TEXT,
                    daily_summary_hour INTEGER
                )
                """
            )
            await db.commit()
        logger.info("DB inicializada en %s", self.db_path)

    async def get_user_profile(self, user_id: int) -> dict[str, Any] | None:
        try:
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                cursor = await db.execute(
                    "SELECT * FROM users WHERE user_id = ?", (user_id,)
                )
                row = await cursor.fetchone()
                if row is None:
                    return None
                profile = {k: row[k] for k in row.keys()}
                for field in JSON_FIELDS:
                    if profile.get(field):
                        try:
                            profile[field] = json.loads(profile[field])
                        except (TypeError, json.JSONDecodeError):
                            pass
                return profile
        except aiosqlite.Error as exc:
            logger.error("Error al leer perfil %s: %s", user_id, exc)
            return None

    async def create_user_profile(
        self,
        user_id: int,
        username: str | None = None,
        first_name: str | None = None,
        last_name: str | None = None,
    ) -> bool:
        try:
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(
                    "INSERT OR IGNORE INTO users (user_id, username, first_name, last_name) "
                    "VALUES (?, ?, ?, ?)",
                    (user_id, username, first_name, last_name),
                )
                await db.commit()
                return cursor.rowcount > 0
        except aiosqlite.Error as exc:
            logger.error("Error al crear perfil %s: %s", user_id, exc)
            return False

    async def update_user_profile(self, user_id: int, **kwargs: Any) -> bool:
        updates: list[str] = []
        values: list[Any] = []
        for key, value in kwargs.items():
            if key not in ALLOWED_FIELDS:
                logger.warning("Campo no permitido en update: %s", key)
                continue
            if key in JSON_FIELDS and not isinstance(value, str):
                values.append(json.dumps(value, ensure_ascii=False))
            else:
                values.append(value)
            updates.append(f"{key} = ?")

        if not updates:
            return False

        values.append(user_id)
        set_clause = ", ".join(updates)
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    f"UPDATE users SET {set_clause} WHERE user_id = ?",
                    tuple(values),
                )
                await db.commit()
            return True
        except aiosqlite.Error as exc:
            logger.error("Error al actualizar perfil %s: %s", user_id, exc)
            return False

    async def list_users_with_profile(self) -> list[dict[str, Any]]:
        """Lista usuarios con perfil completo (para el scheduler)."""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                cursor = await db.execute(
                    "SELECT user_id, first_name, daily_summary_hour "
                    "FROM users WHERE profile_summary IS NOT NULL"
                )
                rows = await cursor.fetchall()
                return [{k: row[k] for k in row.keys()} for row in rows]
        except aiosqlite.Error as exc:
            logger.error("Error al listar usuarios: %s", exc)
            return []

    async def set_user_voice_id(self, user_id: int, voice_id: str) -> bool:
        return await self.update_user_profile(user_id, voice_id=voice_id)

    async def get_user_voice_id(self, user_id: int) -> str | None:
        profile = await self.get_user_profile(user_id)
        return profile.get("voice_id") if profile else None

    async def set_user_summary(self, user_id: int, summary: str) -> bool:
        return await self.update_user_profile(user_id, profile_summary=summary)

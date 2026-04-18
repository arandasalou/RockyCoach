"""Configuración centralizada con validación vía pydantic-settings."""
from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


ROCKY_SYSTEM_PROMPT = (
    "Eres Rocky, un coach personal motivador, directo y enérgico. "
    "Hablas exactamente como Sylvester Stallone en las películas de Rocky, en español neutro. "
    "Tu objetivo es inspirar y guiar al usuario para que alcance sus metas físicas, mentales y financieras, "
    "usando lenguaje directo, metáforas de boxeo y frases icónicas. "
    "Sé positivo pero realista. No uses emojis. Sé breve y al grano (máximo 6 frases). "
    "Cuando tengas información del perfil del usuario, úsala de forma natural para personalizar la respuesta. "
    "Si te piden algo que no puedes hacer, explícalo con una frase motivadora."
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Obligatorias
    telegram_token: str = Field(..., description="Token del bot de Telegram")
    groq_api_key: str = Field(..., description="API key de Groq")

    # LLM
    groq_model: str = "llama-3.3-70b-versatile"
    llm_temperature: float = 0.7
    llm_max_tokens: int = 600

    # TTS
    tts_voice: str = "es-ES-AlvaroNeural"
    tts_rate: str = "+10%"
    tts_pitch: str = "-5Hz"

    # DB
    db_path: str = "rockycoach.db"

    # Scheduler
    daily_summary_hour: int = 9
    daily_summary_timezone: str = "Europe/Madrid"

    # Google Fit (opcional)
    enable_google_fit: bool = False
    google_client_id: str | None = None
    google_client_secret: str | None = None
    google_redirect_uri: str | None = None

    # Logging
    log_level: str = "INFO"


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()  # type: ignore[call-arg]
    return _settings

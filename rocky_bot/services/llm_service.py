"""Cliente async de Groq con reintentos y formateo de prompt seguro."""
from __future__ import annotations

import logging
from typing import Any

from groq import APIStatusError, AsyncGroq, RateLimitError
from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from rocky_bot.config import ROCKY_SYSTEM_PROMPT, get_settings

logger = logging.getLogger(__name__)


class LLMService:
    """Wrapper sobre Groq (Llama) con API asíncrona."""

    def __init__(self) -> None:
        settings = get_settings()
        self._client = AsyncGroq(api_key=settings.groq_api_key)
        self._model = settings.groq_model
        self._temperature = settings.llm_temperature
        self._max_tokens = settings.llm_max_tokens

    def _build_system_prompt(self, user_profile: dict[str, Any] | None) -> str:
        if not user_profile:
            return ROCKY_SYSTEM_PROMPT
        summary = user_profile.get("profile_summary") or "perfil no disponible"
        risk = user_profile.get("risk_tolerance") or "no especificada"
        return (
            f"{ROCKY_SYSTEM_PROMPT}\n\n"
            f"[Perfil del usuario]\n{summary}\n"
            f"[Tolerancia al riesgo financiero]\n{risk}"
        )

    async def get_rocky_response(
        self,
        user_message: str,
        user_profile: dict[str, Any] | None = None,
        chat_history: list[dict[str, str]] | None = None,
    ) -> str:
        system_content = self._build_system_prompt(user_profile)
        messages: list[dict[str, str]] = [
            {"role": "system", "content": system_content}
        ]
        if chat_history:
            messages.extend(chat_history)
        messages.append({"role": "user", "content": user_message})

        try:
            async for attempt in AsyncRetrying(
                stop=stop_after_attempt(3),
                wait=wait_exponential(multiplier=1, min=1, max=8),
                retry=retry_if_exception_type((RateLimitError, APIStatusError)),
                reraise=True,
            ):
                with attempt:
                    completion = await self._client.chat.completions.create(
                        model=self._model,
                        messages=messages,
                        temperature=self._temperature,
                        max_tokens=self._max_tokens,
                    )
                    content = completion.choices[0].message.content
                    return content or ""
        except Exception as exc:  # noqa: BLE001
            logger.exception("Error al llamar a Groq: %s", exc)
            return (
                "Lo siento, campeón. Parece que mis cuerdas vocales están un poco oxidadas. "
                "Inténtalo de nuevo en un momento."
            )
        return ""

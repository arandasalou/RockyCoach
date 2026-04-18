"""Servicio de Google Fit (opcional). Requiere webhook + OAuth configurados."""
from __future__ import annotations

import base64
import json
import logging
import os
from typing import Any

from rocky_bot.config import get_settings
from rocky_bot.services.user_profile import UserProfileService

logger = logging.getLogger(__name__)

SCOPES = [
    "https://www.googleapis.com/auth/fitness.activity.read",
    "https://www.googleapis.com/auth/fitness.location.read",
    "https://www.googleapis.com/auth/fitness.body.read",
]


class GoogleFitService:
    """Wrapper Google Fit. Si no está habilitado, los métodos devuelven valores neutros."""

    def __init__(self, user_profile_service: UserProfileService) -> None:
        self.user_profile_service = user_profile_service
        self._settings = get_settings()
        self._enabled = bool(
            self._settings.enable_google_fit
            and self._settings.google_client_id
            and self._settings.google_client_secret
            and self._settings.google_redirect_uri
        )
        if not self._enabled:
            logger.info(
                "Google Fit deshabilitado (ENABLE_GOOGLE_FIT=false o faltan credenciales)"
            )

    @property
    def enabled(self) -> bool:
        return self._enabled

    def _build_client_config(self) -> dict[str, Any]:
        return {
            "web": {
                "client_id": self._settings.google_client_id,
                "client_secret": self._settings.google_client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                "redirect_uris": [self._settings.google_redirect_uri],
            }
        }

    async def get_auth_url(self, user_id: int) -> str:
        if not self._enabled:
            raise RuntimeError("Google Fit no está habilitado.")
        from google_auth_oauthlib.flow import Flow

        flow = Flow.from_client_config(
            self._build_client_config(),
            scopes=SCOPES,
            redirect_uri=self._settings.google_redirect_uri,
        )
        state_payload = {"user_id": user_id, "nonce": os.urandom(16).hex()}
        state_str = base64.urlsafe_b64encode(
            json.dumps(state_payload).encode()
        ).decode()
        auth_url, _ = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            state=state_str,
        )
        await self.user_profile_service.update_user_profile(
            user_id, google_oauth_state=state_str
        )
        return auth_url

    async def exchange_code_for_token(
        self, auth_code: str, state: str
    ) -> int | None:
        """Devuelve el user_id en caso de éxito, o None si falla."""
        if not self._enabled:
            return None
        from google_auth_oauthlib.flow import Flow

        try:
            payload = json.loads(base64.urlsafe_b64decode(state.encode()).decode())
            user_id = payload.get("user_id")
        except (ValueError, TypeError) as exc:
            logger.error("State OAuth inválido: %s", exc)
            return None
        if not user_id:
            return None

        profile = await self.user_profile_service.get_user_profile(user_id)
        if not profile or profile.get("google_oauth_state") != state:
            logger.error("State OAuth no coincide para user %s", user_id)
            return None

        flow = Flow.from_client_config(
            self._build_client_config(),
            scopes=SCOPES,
            redirect_uri=self._settings.google_redirect_uri,
        )
        flow.fetch_token(code=auth_code)
        await self.user_profile_service.update_user_profile(
            user_id, google_credentials=flow.credentials.to_json()
        )
        return int(user_id)

    async def get_daily_activity_summary(self, user_id: int) -> str:
        if not self._enabled:
            return ""
        profile = await self.user_profile_service.get_user_profile(user_id)
        if not profile or not profile.get("google_credentials"):
            return ""
        # Implementación real de Google Fit: consultar dataSources/datasets.
        # Si no está implementado, no inventamos datos. Devolvemos vacío.
        return ""

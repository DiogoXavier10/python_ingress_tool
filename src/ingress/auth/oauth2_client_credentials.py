from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from typing import Any, Mapping, MutableMapping, Optional

import requests

from .base import AuthProvider
from ..core.errors import AuthError, ConfigError
from ..core.logging import get_logger, log

@dataclass
class OAuth2ClientCredentialsAuth(AuthProvider):
    token_url: str
    client_id: str
    client_secret: str
    scope: Optional[str] = None
    audience: Optional[str] = None
    timeout_s: float = 10.0

    _access_token: Optional[str] = field(default=None, init=False, repr=False)
    _expires_at: float = field(default=0.0, init=False, repr=False)

    def apply(self, headers: MutableMapping[str, str], params: MutableMapping[str, str]) -> None:
        token = self._get_token()
        headers["Authorization"] = f"Bearer {token}"

    def _get_token(self) -> str:
        now = time.time()
        if self._access_token and now < (self._expires_at - 30):  # 30s safety buffer
            return self._access_token

        logger = get_logger(__name__)
        data = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
        }
        if self.scope:
            data["scope"] = self.scope
        if self.audience:
            data["audience"] = self.audience

        try:
            resp = requests.post(self.token_url, data=data, timeout=self.timeout_s)
        except Exception as e:
            raise AuthError(f"OAuth2 token request failed: {e}") from e

        if resp.status_code >= 400:
            raise AuthError(f"OAuth2 token request failed with status {resp.status_code}: {resp.text[:500]}")

        payload = resp.json()
        access_token = payload.get("access_token")
        expires_in = payload.get("expires_in", 3600)
        if not access_token:
            raise AuthError(f"OAuth2 response missing access_token. Keys: {sorted(payload)}")

        self._access_token = str(access_token)
        self._expires_at = now + float(expires_in)
        log(logger, 20, "oauth2_token_acquired", expires_in=expires_in)
        return self._access_token

    @classmethod
    def from_config(cls, cfg: Mapping[str, Any], **_: Any) -> "OAuth2ClientCredentialsAuth":
        token_url = cfg.get("token_url")
        client_id = cfg.get("client_id") or os.getenv(str(cfg.get("client_id_env", "")))
        client_secret = cfg.get("client_secret") or os.getenv(str(cfg.get("client_secret_env", "")))
        if not token_url or not client_id or not client_secret:
            raise ConfigError(
                "OAuth2ClientCredentialsAuth requires token_url and client_id/client_secret (or env vars)")

        return cls(
            token_url=str(token_url),
            client_id=str(client_id),
            client_secret=str(client_secret),
            scope=str(cfg["scope"]) if cfg.get("scope") else None,
            audience=str(cfg["audience"]) if cfg.get("audience") else None,
            timeout_s=float(cfg.get("timeout_s", 10.0)),
        )

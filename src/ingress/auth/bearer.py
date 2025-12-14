from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Mapping, MutableMapping, Optional

from ..core.errors import ConfigError
from .base import AuthProvider

@dataclass
class BearerTokenAuth(AuthProvider):
    token: str

    def apply(self, headers: MutableMapping[str, str], params: MutableMapping[str, str]) -> None:
        headers["Authorization"] = f"Bearer {self.token}"

    @classmethod
    def from_config(cls, cfg: Mapping[str, Any], **_: Any) -> "BearerTokenAuth":
        token = cfg.get("token")
        token_env = cfg.get("token_env")
        if not token and token_env:
            token = os.getenv(str(token_env))
        if not token:
            raise ConfigError("BearerTokenAuth requires 'token' or 'token_env'")
        return cls(token=str(token))

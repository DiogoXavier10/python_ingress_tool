from __future__ import annotations

import base64
import os
from dataclasses import dataclass
from typing import Any, Mapping, MutableMapping

from .base import AuthProvider


@dataclass(frozen=True, slots=True)
class BasicAuthProvider(AuthProvider):

    username_env: str = "BASIC_AUTH_USERNAME"
    password_env: str = "BASIC_AUTH_PASSWORD"

    def apply(self, headers: MutableMapping[str, str], params: MutableMapping[str, str]) -> None:
        username = os.environ.get(self.username_env)
        password = os.environ.get(self.password_env)

        if username is None or password is None:
            raise ValueError(
                f"Missing Basic Auth env vars: {self.username_env} and/or {self.password_env}"
            )

        token = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
        headers["Authorization"] = f"Basic {token}"

    @classmethod
    def from_config(cls, cfg: Mapping[str, Any], **_: Any) -> "AuthProvider":
        return cls(
            username_env=str(cfg.get("username_env", "BASIC_AUTH_USERNAME")),
            password_env=str(cfg.get("password_env", "BASIC_AUTH_PASSWORD")),
        )

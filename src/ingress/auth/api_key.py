from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Mapping, MutableMapping, Optional

from .base import AuthProvider
from ..core.errors import ConfigError


@dataclass
class ApiKeyAuth(AuthProvider):
    key: str
    header_name: Optional[str] = None
    query_param: Optional[str] = None

    def apply(self, headers: MutableMapping[str, str], params: MutableMapping[str, str]) -> None:
        if self.header_name:
            headers[self.header_name] = self.key
        if self.query_param:
            params[self.query_param] = self.key

    @classmethod
    def from_config(cls, cfg: Mapping[str, Any], **_: Any) -> "ApiKeyAuth":
        key_env = cfg.get("key_env")
        key_value = cfg.get("key")
        key = None
        if key_value:
            key = str(key_value)
        elif key_env:
            key = os.getenv(str(key_env))
        if not key:
            raise ConfigError("ApiKeyAuth requires 'key' or 'key_env'")

        header_name = cfg.get("header_name")
        query_param = cfg.get("query_param")
        if not header_name and not query_param:
            raise ConfigError("ApiKeyAuth requires 'header_name' and/or 'query_param'")
        return cls(key=key, header_name=str(header_name) if header_name else None,
                   query_param=str(query_param) if query_param else None)

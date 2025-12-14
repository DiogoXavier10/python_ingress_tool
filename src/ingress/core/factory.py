from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Type, TypeVar

from .errors import ConfigError
from .registry import Registry

T = TypeVar("T")


@dataclass(frozen=True)
class Factory:

    registry: Registry[Any]

    def create(self, cfg: Mapping[str, Any], **extra_kwargs: Any) -> Any:
        if "type" not in cfg:
            raise ConfigError(f"Missing 'type' in {self.registry.kind} config: {dict(cfg)}")
        cls = self.registry.get(str(cfg["type"]))
        # Convention: components implement classmethod from_config(...)
        if not hasattr(cls, "from_config"):
            raise ConfigError(f"{cls.__name__} must implement from_config(...)")
        return cls.from_config(cfg, **extra_kwargs)  # type: ignore[misc]

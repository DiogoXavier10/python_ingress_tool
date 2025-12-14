from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Mapping, MutableMapping

class AuthProvider(ABC):

    @abstractmethod
    def apply(self, headers: MutableMapping[str, str], params: MutableMapping[str, str]) -> None:
        """Mutate headers/params in-place to apply auth."""

    @classmethod
    @abstractmethod
    def from_config(cls, cfg: Mapping[str, Any], **_: Any) -> "AuthProvider":
        ...

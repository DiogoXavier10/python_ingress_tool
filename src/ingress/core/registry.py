from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, Generic, Optional, Type, TypeVar

from .errors import RegistryError

T = TypeVar("T")


@dataclass
class Registry(Generic[T]):

    kind: str
    _items: Dict[str, Type[T]]

    def __init__(self, kind: str) -> None:
        self.kind = kind
        self._items = {}

    def register(self, type_name: str, cls: Type[T]) -> None:
        key = type_name.lower()
        if key in self._items:
            raise RegistryError(f"{self.kind} '{type_name}' is already registered")
        self._items[key] = cls

    def get(self, type_name: str) -> Type[T]:
        key = type_name.lower()
        if key not in self._items:
            raise RegistryError(f"Unknown {self.kind} type '{type_name}'. Registered: {sorted(self._items)}")
        return self._items[key]

    def registered(self) -> list[str]:
        return sorted(self._items.keys())

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, BinaryIO, Iterable, Mapping, Optional, Protocol


class WriteResult(Protocol):
    uri: str


@dataclass(frozen=True)
class StoredObject:
    uri: str
    size_bytes: int
    content_type: Optional[str] = None


class FileSystem(ABC):

    @abstractmethod
    def write_bytes(self, key: str, data: bytes, *, content_type: Optional[str] = None, metadata: Optional[Mapping[str, str]] = None) -> StoredObject:
        ...

    @classmethod
    @abstractmethod
    def from_config(cls, cfg: Mapping[str, Any], **_: Any) -> "FileSystem":
        ...

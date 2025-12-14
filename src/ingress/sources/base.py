from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Mapping, Optional

from ..filesystems.base import FileSystem


@dataclass(frozen=True)
class SourceRun:
    run_id: str
    records: int
    bytes_written: int


class Source(ABC):
    name: str

    @abstractmethod
    def run(self) -> SourceRun:
        ...

    @classmethod
    @abstractmethod
    def from_config(cls, cfg: Mapping[str, Any], **kwargs: Any) -> "Source":
        ...

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, BinaryIO, Mapping, Optional

from ..core.errors import ConfigError, FileSystemError
from .base import FileSystem, StoredObject


@dataclass
class LocalFileSystem(FileSystem):
    base_path: Path

    def _full_path(self, key: str) -> Path:
        safe_key = key.lstrip("/").replace("..", "_")
        return self.base_path / safe_key

    def write_bytes(self, key: str, data: bytes, *, content_type: Optional[str] = None, metadata: Optional[Mapping[str, str]] = None) -> StoredObject:
        path = self._full_path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            path.write_bytes(data)
        except Exception as e:
            raise FileSystemError(f"Local write failed for {path}: {e}") from e
        return StoredObject(uri=str(path), size_bytes=len(data), content_type=content_type)

    @classmethod
    def from_config(cls, cfg: Mapping[str, Any], **_: Any) -> "LocalFileSystem":
        base_path = cfg.get("base_path") or os.getenv("LOCAL_BASE_PATH") or "/tmp/ingress"
        return cls(base_path=Path(str(base_path)))

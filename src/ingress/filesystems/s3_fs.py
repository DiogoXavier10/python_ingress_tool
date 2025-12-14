from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from typing import Any, BinaryIO, Mapping, Optional

import boto3
from botocore.client import BaseClient

from ..core.errors import ConfigError, FileSystemError
from .base import FileSystem, StoredObject


@dataclass
class S3FileSystem(FileSystem):
    bucket: str
    prefix: str = ""
    client: BaseClient | None = None

    def _client(self) -> BaseClient:
        return self.client or boto3.client("s3")

    def _key(self, key: str) -> str:
        key = key.lstrip("/")
        if self.prefix:
            return f"{self.prefix.rstrip('/')}/{key}"
        return key

    def write_bytes(self, key: str, data: bytes, *, content_type: Optional[str] = None, metadata: Optional[Mapping[str, str]] = None) -> StoredObject:
        s3_key = self._key(key)
        kwargs: dict[str, Any] = {"Bucket": self.bucket, "Key": s3_key, "Body": data}
        if content_type:
            kwargs["ContentType"] = content_type
        if metadata:
            kwargs["Metadata"] = dict(metadata)
        try:
            self._client().put_object(**kwargs)
        except Exception as e:
            raise FileSystemError(f"S3 put_object failed for s3://{self.bucket}/{s3_key}: {e}") from e
        return StoredObject(uri=f"s3://{self.bucket}/{s3_key}", size_bytes=len(data), content_type=content_type)

    @classmethod
    def from_config(cls, cfg: Mapping[str, Any], **_: Any) -> "S3FileSystem":
        bucket = cfg.get("bucket") or os.getenv("S3_BUCKET")
        if not bucket:
            raise ConfigError("S3FileSystem requires 'bucket' (or S3_BUCKET env var)")
        prefix = str(cfg.get("prefix", "") or "")
        return cls(bucket=str(bucket), prefix=prefix)

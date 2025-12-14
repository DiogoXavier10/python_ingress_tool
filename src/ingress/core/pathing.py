from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone, date
from typing import Optional
from uuid import uuid4


_SAFE = re.compile(r"[^a-zA-Z0-9._=-]+")


def slug(s: str) -> str:
    s = s.strip()
    s = _SAFE.sub("_", s)
    return s[:120] if len(s) > 120 else s


@dataclass(frozen=True)
class NamingStrategy:
    source_name: str
    endpoint_name: str
    run_id: str
    ingest_date: str

    @staticmethod
    def new(source_name: str, endpoint_name: str, run_id: Optional[str] = None, ingest_date: Optional[date] = None) -> "NamingStrategy":
        now = datetime.now(timezone.utc)
        return NamingStrategy(
            source_name=slug(source_name),
            endpoint_name=slug(endpoint_name),
            run_id=run_id or str(uuid4()),
            ingest_date=ingest_date or now.date().isoformat(),
        )

    def object_key(self, *, ts_ms: int, seq: int, ext: str) -> str:
        return (
            f"raw/{self.source_name}/{self.endpoint_name}/"
            f"ingest_date={self.ingest_date}/run_id={self.run_id}/"
            f"{ts_ms:013d}_{seq:06d}.{ext.lstrip('.')}"
        )

    def meta_key(self, *, ts_ms: int, seq: int) -> str:
        return self.object_key(ts_ms=ts_ms, seq=seq, ext="meta.json")

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone, date
from typing import Any, Mapping, Optional

import requests

from ..auth.base import AuthProvider
from ..core.errors import ConfigError, FatalHttpError, TransientHttpError
from ..core.logging import get_logger, log
from ..core.pathing import NamingStrategy, slug
from ..core.retry import RetryPolicy, retry
from ..filesystems.base import FileSystem
from .base import Source, SourceRun


def _guess_ext(content_type: Optional[str], body_sample: bytes) -> tuple[str, Optional[str]]:
    ct = (content_type or "").lower()
    if "application/json" in ct or "text/json" in ct or body_sample.lstrip().startswith(b"{"):
        return "json", "application/json"
    if ct.startswith("text/") or body_sample[:100].decode("utf-8", errors="ignore").isprintable():
        return "txt", content_type or "text/plain"
    return "bin", content_type


class PaginationStrategy:

    def next(
        self, *, last_response: requests.Response, state: dict[str, Any]
    ) -> Optional[dict[str, Any]]:
        raise NotImplementedError


@dataclass
class PageParamPagination(PaginationStrategy):

    page_param: str = "page"
    start: int = 1
    max_pages: int = 10_000

    def next(
        self, *, last_response: requests.Response, state: dict[str, Any]
    ) -> Optional[dict[str, Any]]:
        page = int(state.get("page", self.start))
        page += 1
        if page > self.max_pages:
            return None
        state["page"] = page
        return {self.page_param: str(page)}


@dataclass
class EndpointSpec:
    name: str
    url: str
    method: str = "GET"
    params: dict[str, str] = None  # type: ignore[assignment]
    headers: dict[str, str] = None  # type: ignore[assignment]
    timeout_s: float = 20.0
    pagination: Optional[PaginationStrategy] = None

    def __post_init__(self) -> None:
        if self.params is None:
            self.params = {}
        if self.headers is None:
            self.headers = {}


@dataclass
class ApiSource(Source):
    name: str
    filesystem: FileSystem
    auth: Optional[AuthProvider]
    endpoints: list[EndpointSpec]
    store_metadata: bool = True
    retry_policy: RetryPolicy = RetryPolicy()
    user_agent: str = "ingress-tool/0.1"
    ingest_date: Optional[date] = None

    def run(self) -> SourceRun:
        logger = get_logger(__name__)

        run_id: Optional[str] = None
        records = 0
        bytes_written = 0

        session = requests.Session()
        session.headers.update({"User-Agent": self.user_agent})

        for ep in self.endpoints:
            naming = NamingStrategy.new(self.name, ep.name, ingest_date = self.ingest_date) if run_id is None else NamingStrategy.new(
                self.name, ep.name, run_id=run_id, ingest_date = self.ingest_date
            )
            run_id = naming.run_id

            seq = 0
            state: dict[str, Any] = {"page": 1}
            next_params: Optional[dict[str, str]] = dict(ep.params)

            while next_params is not None:
                seq += 1
                ts_ms = int(time.time() * 1000)

                def do_request() -> requests.Response:
                    headers: dict[str, str] = dict(ep.headers)
                    params: dict[str, str] = dict(next_params or {})

                    if self.auth:
                        self.auth.apply(headers, params)

                    resp = session.request(
                        method=ep.method.upper(),
                        url=ep.url,
                        headers=headers,
                        params=params,
                        timeout=ep.timeout_s,
                        stream=False,
                    )

                    if resp.status_code == 429 or 500 <= resp.status_code <= 599:
                        raise TransientHttpError(f"HTTP {resp.status_code} from {ep.url}")

                    if 400 <= resp.status_code <= 499:
                        snippet = (resp.text or "")[:500]
                        raise FatalHttpError(f"HTTP {resp.status_code} from {ep.url}: {snippet}")

                    return resp

                resp = retry(
                    do_request,
                    retry_on=[TransientHttpError, requests.RequestException],
                    policy=self.retry_policy,
                    on_retry=lambda attempt, exc, delay: log(
                        logger,
                        30,
                        "http_retry",
                        attempt=attempt,
                        delay_s=delay,
                        endpoint=ep.name,
                        url=ep.url,
                        error=str(exc),
                    ),
                )

                content_type = resp.headers.get("Content-Type")

                body: bytes = resp.content
                sample = body[:2048]
                ext, normalized_ct = _guess_ext(content_type, sample)

                key = naming.object_key(ts_ms=ts_ms, seq=seq, ext=ext)

                stored = self.filesystem.write_bytes(
                    key,
                    body,
                    content_type=normalized_ct,
                    metadata={
                        "source": slug(self.name),
                        "endpoint": slug(ep.name),
                    },
                )

                records += 1
                bytes_written += stored.size_bytes

                if self.store_metadata:
                    meta = {
                        "ts_utc": datetime.now(timezone.utc).isoformat(),
                        "source": self.name,
                        "endpoint": ep.name,
                        "url": ep.url,
                        "method": ep.method.upper(),
                        "status_code": resp.status_code,
                        "content_type": content_type,
                        "content_length": resp.headers.get("Content-Length"),
                        "stored_uri": stored.uri,
                        "seq": seq,
                        "run_id": naming.run_id,
                        "request_id": resp.headers.get("x-request-id") or resp.headers.get("x-amzn-requestid"),
                    }
                    meta_key = naming.meta_key(ts_ms=ts_ms, seq=seq)
                    self.filesystem.write_bytes(
                        meta_key,
                        json.dumps(meta, ensure_ascii=False).encode("utf-8"),
                        content_type="application/json",
                    )

                log(
                    logger,
                    20,
                    "payload_stored",
                    source=self.name,
                    endpoint=ep.name,
                    uri=stored.uri,
                    bytes=stored.size_bytes,
                    seq=seq,
                    run_id=naming.run_id,
                )

                if ep.pagination:
                    nxt = ep.pagination.next(last_response=resp, state=state)
                    if nxt is None:
                        next_params = None
                    else:
                        merged = dict(ep.params)
                        merged.update(nxt)
                        next_params = merged
                else:
                    next_params = None

        return SourceRun(run_id=run_id or "unknown", records=records, bytes_written=bytes_written)

    @classmethod
    def from_config(cls, cfg: Mapping[str, Any], **kwargs: Any) -> "ApiSource":
        name = cfg.get("name")
        if not name:
            raise ConfigError("ApiSource requires 'name'")

        ingest_date_cfg = cfg.get("ingest_date")
        ingest_date = None
        if ingest_date_cfg:
            ingest_date = date.fromisoformat(str(ingest_date_cfg))

        filesystem: FileSystem = kwargs["filesystem"]
        auth: Optional[AuthProvider] = kwargs.get("auth")

        endpoints_cfg = cfg.get("endpoints") or []
        if isinstance(endpoints_cfg, Mapping):
            endpoints_cfg = [endpoints_cfg]
        if not endpoints_cfg:
            raise ConfigError("ApiSource requires at least one endpoint in 'endpoints'")

        endpoints: list[EndpointSpec] = []
        for e in endpoints_cfg:
            ep_name = e.get("name") or "default"
            url = e.get("url")
            if not url:
                raise ConfigError("Endpoint requires 'url'")

            method = str(e.get("method", "GET"))
            params = {str(k): str(v) for k, v in (e.get("params") or {}).items()}
            headers = {str(k): str(v) for k, v in (e.get("headers") or {}).items()}
            timeout_s = float(e.get("timeout_s", 20.0))

            pagination: Optional[PaginationStrategy] = None
            p_cfg = e.get("pagination")
            if p_cfg:
                p_type = str(p_cfg.get("type", "page_param"))
                if p_type == "page_param":
                    pagination = PageParamPagination(
                        page_param=str(p_cfg.get("page_param", "page")),
                        start=int(p_cfg.get("start", 1)),
                        max_pages=int(p_cfg.get("max_pages", 10_000)),
                    )
                else:
                    raise ConfigError(f"Unknown pagination type: {p_type}")

            endpoints.append(
                EndpointSpec(
                    name=str(ep_name),
                    url=str(url),
                    method=method,
                    params=params,
                    headers=headers,
                    timeout_s=timeout_s,
                    pagination=pagination,
                )
            )

        rp_cfg = cfg.get("retry_policy") or {}
        retry_policy = RetryPolicy(
            max_attempts=int(rp_cfg.get("max_attempts", 5)),
            base_delay_s=float(rp_cfg.get("base_delay_s", 0.5)),
            max_delay_s=float(rp_cfg.get("max_delay_s", 10.0)),
            jitter=float(rp_cfg.get("jitter", 0.2)),
        )

        return cls(
            name=str(name),
            filesystem=filesystem,
            auth=auth,
            endpoints=endpoints,
            store_metadata=bool(cfg.get("store_metadata", True)),
            retry_policy=retry_policy,
            user_agent=str(cfg.get("user_agent", "ingress-tool/0.1")),
            ingest_date=ingest_date,
        )

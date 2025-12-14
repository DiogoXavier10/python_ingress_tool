from __future__ import annotations

import io
from pathlib import Path
from unittest.mock import MagicMock, patch

import requests

from ingress.auth.api_key import ApiKeyAuth
from ingress.filesystems.local_fs import LocalFileSystem
from ingress.sources.api_source import ApiSource


class FakeRaw:
    def __init__(self, data: bytes):
        self._bio = io.BytesIO(data)

    def read(self, n: int = -1, decode_content: bool = False):
        return self._bio.read(n)


def make_response(status: int, data: bytes, headers=None):
    r = requests.Response()
    r.status_code = status
    r._content = data
    r.headers = headers or {"Content-Type": "application/json"}
    r.raw = FakeRaw(data)
    return r


def test_api_source_fetch_and_write(tmp_path: Path):
    fs = LocalFileSystem.from_config({"type": "local", "base_path": str(tmp_path)})
    auth = ApiKeyAuth.from_config({"type": "api_key", "key": "k", "header_name": "X-API-Key"})

    cfg = {
        "type": "api",
        "name": "test_api",
        "store_metadata": True,
        "endpoints": {"name": "things", "url": "https://example.com/things"},
    }

    with patch.object(requests, "Session") as session_cls:
        session = MagicMock()
        session.request.return_value = make_response(200, b'{"ok": true}', {"Content-Type": "application/json"})
        session_cls.return_value = session

        src = ApiSource.from_config(cfg, filesystem=fs, auth=auth)
        result = src.run()

    # Confirm at least one payload and meta were written
    files = list(tmp_path.rglob("*"))
    assert any(f.name.endswith(".json") and "meta" not in f.name for f in files)
    assert any(f.name.endswith(".meta.json") for f in files)
    assert result.records == 1
    assert result.bytes_written > 0

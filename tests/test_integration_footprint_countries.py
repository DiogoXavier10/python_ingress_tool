from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from ingress.auth.basic import BasicAuthProvider
from ingress.filesystems.local_fs import LocalFileSystem
from ingress.sources.api_source import ApiSource, EndpointSpec


@pytest.mark.integration
def test_ingests_real_footprint_countries_to_local(tmp_path: Path) -> None:
    """
    Real integration test:
    - Calls https://api.footprintnetwork.org/v1/countries
    - Writes raw payload to LocalFileSystem
    - Asserts a JSON file exists and is parseable
    """

    user = os.getenv("FP_USER")
    pwd = os.getenv("FP_PASS")
    if not user or not pwd:
        pytest.skip("Set FP_USER and FP_PASS to run this integration test.")

    fs = LocalFileSystem(base_path=str(tmp_path))
    auth = BasicAuthProvider(username_env="FP_USER", password_env="FP_PASS")

    src = ApiSource(
        name="footprint",
        filesystem=fs,
        auth=auth,
        endpoints=[
            EndpointSpec(
                name="countries",
                url="https://api.footprintnetwork.org/v1/countries",
                method="GET",
                timeout_s=20.0,
            )
        ],
        # If you leave metadata on, you will likely get 2 JSON files (payload + meta).
        store_metadata=False,
    )

    result = src.run()

    # Expect exactly one payload json file (metadata disabled)
    payload_files = list(tmp_path.rglob("*.json"))
    assert len(payload_files) == 1

    raw_bytes = payload_files[0].read_bytes()
    assert len(raw_bytes) > 0

    # Validate it's JSON (but do NOT transform it)
    parsed = json.loads(raw_bytes.decode("utf-8"))
    # Make a conservative assertion that doesn't depend on exact schema
    assert isinstance(parsed, (dict, list))

    assert result.records == 1
    assert result.bytes_written == len(raw_bytes)

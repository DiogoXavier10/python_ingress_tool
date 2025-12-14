from __future__ import annotations

import os
import time

import pytest

from ingress.auth.api_key import ApiKeyAuth
from ingress.auth.bearer import BearerTokenAuth


def test_api_key_header():
    auth = ApiKeyAuth.from_config({"type": "api_key", "key": "abc", "header_name": "X-API-Key"})
    headers, params = {}, {}
    auth.apply(headers, params)
    assert headers["X-API-Key"] == "abc"
    assert params == {}


def test_api_key_query_param():
    auth = ApiKeyAuth.from_config({"type": "api_key", "key": "abc", "query_param": "api_key"})
    headers, params = {}, {}
    auth.apply(headers, params)
    assert params["api_key"] == "abc"
    assert headers == {}


def test_bearer_token_from_env(monkeypatch):
    monkeypatch.setenv("TOKEN_ENV", "t0k")
    auth = BearerTokenAuth.from_config({"type": "bearer", "token_env": "TOKEN_ENV"})
    headers, params = {}, {}
    auth.apply(headers, params)
    assert headers["Authorization"] == "Bearer t0k"

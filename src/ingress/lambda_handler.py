from __future__ import annotations

import json
import os
from typing import Any, Dict, Mapping, Optional

from .auth.api_key import ApiKeyAuth
from .auth.basic import BasicAuthProvider
from .auth.bearer import BearerTokenAuth
from .auth.oauth2_client_credentials import OAuth2ClientCredentialsAuth
from .core.logging import get_logger, log
from .core.registry import Registry
from .filesystems.local_fs import LocalFileSystem
from .filesystems.s3_fs import S3FileSystem
from .pipeline.runner import IngressApp
from .sources.api_source import ApiSource


def build_app() -> IngressApp:
    fs_reg: Registry = Registry("filesystem")
    fs_reg.register("local", LocalFileSystem)
    fs_reg.register("s3", S3FileSystem)

    auth_reg: Registry = Registry("auth")
    auth_reg.register("api_key", ApiKeyAuth)
    auth_reg.register("bearer", BearerTokenAuth)
    auth_reg.register("oauth2_client_credentials", OAuth2ClientCredentialsAuth)
    auth_reg.register("basic", BasicAuthProvider)

    src_reg: Registry = Registry("source")
    src_reg.register("api", ApiSource)

    return IngressApp(filesystem_registry=fs_reg, auth_registry=auth_reg, source_registry=src_reg)


def _load_config(event: Mapping[str, Any]) -> Dict[str, Any]:
    # Priority:
    # 1) event["config"] as dict
    # 2) event["config_json"] as json string
    # 3) env CONFIG_JSON
    cfg = event.get("config")
    if isinstance(cfg, dict):
        return cfg

    cfg_json = event.get("config_json") or os.getenv("CONFIG_JSON")
    if cfg_json:
        return json.loads(cfg_json)

    raise ValueError("No config provided. Provide event['config'], event['config_json'], or env CONFIG_JSON.")


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    logger = get_logger(__name__)
    log(logger, 20, "lambda_invoke", request_id=getattr(context, "aws_request_id", None))

    config = _load_config(event)
    runner = build_app().build_runner()
    result = runner.run(config)

    return {
        "run_id": result.run_id,
        "records": result.records,
        "bytes_written": result.bytes_written,
    }

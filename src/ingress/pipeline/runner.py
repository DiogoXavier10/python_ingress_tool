from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Optional

from ..auth.base import AuthProvider
from ..core.errors import ConfigError
from ..core.factory import Factory
from ..core.logging import get_logger, log
from ..core.registry import Registry
from ..filesystems.base import FileSystem
from ..sources.base import Source, SourceRun


@dataclass(frozen=True)
class IngressApp:

    filesystem_registry: Registry[FileSystem]
    auth_registry: Registry[AuthProvider]
    source_registry: Registry[Source]

    def build_runner(self) -> "IngressRunner":
        return IngressRunner(
            fs_factory=Factory(self.filesystem_registry),
            auth_factory=Factory(self.auth_registry),
            source_factory=Factory(self.source_registry),
        )

@dataclass
class IngressRunner:
    fs_factory: Factory
    auth_factory: Factory
    source_factory: Factory

    def run(self, config: Mapping[str, Any]) -> SourceRun:
        logger = get_logger(__name__)

        fs_cfg = config.get("filesystem")
        if not fs_cfg:
            raise ConfigError("Config requires 'filesystem' section")
        filesystem: FileSystem = self.fs_factory.create(fs_cfg)

        auth_cfg = config.get("auth")
        auth: Optional[AuthProvider] = None
        if auth_cfg:
            auth = self.auth_factory.create(auth_cfg)

        source_cfg = config.get("source")
        if not source_cfg:
            raise ConfigError("Config requires 'source' section")
        source: Source = self.source_factory.create(source_cfg, filesystem=filesystem, auth=auth)

        log(logger, 20, "ingress_start", source=getattr(source, "name", "unknown"))
        result = source.run()
        log(logger, 20, "ingress_complete", run_id=result.run_id, records=result.records, bytes_written=result.bytes_written)
        return result

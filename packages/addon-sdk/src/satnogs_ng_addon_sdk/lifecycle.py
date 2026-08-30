from __future__ import annotations
from enum import StrEnum
from typing import Protocol, runtime_checkable

from .context import RuntimeContext
from .manifest import AddonManifest

class AddonState(StrEnum):
    CREATED = "created"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    STOPPED = "stopped"
    FAILED = "failed"

@runtime_checkable
class Addon(Protocol):
    @property
    def manifest(self) -> AddonManifest: ...
    @property
    def state(self) -> AddonState: ...
    async def start(self, context: RuntimeContext) -> None: ...
    async def stop(self) -> None: ...

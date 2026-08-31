from __future__ import annotations

from enum import StrEnum
from typing import Protocol

from .observation_job import ObservationJob

class ObservationExecutionMode(StrEnum):
    LOCKED = "locked"
    LIVE = "live"

class ObservationExecutionBlocked(RuntimeError):
    pass

class ObservationExecutor(Protocol):
    @property
    def mode(self) -> ObservationExecutionMode: ...
    async def execute(self, job: ObservationJob) -> None: ...

class LockedObservationExecutor:
    @property
    def mode(self) -> ObservationExecutionMode:
        return ObservationExecutionMode.LOCKED

    async def execute(self, job: ObservationJob) -> None:
        raise ObservationExecutionBlocked(f"observation execution is locked: {job.id}")

from __future__ import annotations
from enum import StrEnum
from pathlib import Path
from typing import Mapping

from satnogs_ng_addon_sdk import RuntimeContext, StationEvent

from .discovery import discover_addons
from .event_bus import EventBus
from .registry import AddonRegistry
from .supervisor import AddonSupervisor

class RuntimeState(StrEnum):
    CREATED = "created"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    STOPPED = "stopped"
    FAILED = "failed"

class StationRuntime:
    def __init__(self, station_id: int, data_dir: Path, configuration: Mapping[str, object] | None = None) -> None:
        self._events = EventBus()
        self._registry: AddonRegistry = discover_addons()
        self._supervisor = AddonSupervisor(self._registry)
        self._context = RuntimeContext(station_id, data_dir, self._events, configuration or {})
        self._state = RuntimeState.CREATED
    @property
    def state(self) -> RuntimeState:
        return self._state
    @property
    def events(self) -> EventBus:
        return self._events
    @property
    def addon_names(self) -> tuple[str, ...]:
        return tuple(manifest.name for manifest in self._registry.manifests())
    async def start(self) -> None:
        if self._state not in {RuntimeState.CREATED, RuntimeState.STOPPED}:
            raise RuntimeError(f"runtime cannot start from {self._state}")
        self._state = RuntimeState.STARTING
        try:
            await self._supervisor.start_all(self._context)
            self._state = RuntimeState.RUNNING
            await self._events.publish(StationEvent("station.runtime.started", {"station_id": self._context.station_id, "addons": self.addon_names}))
        except Exception as error:
            self._state = RuntimeState.FAILED
            try:
                await self._supervisor.stop_all()
            except Exception as shutdown_error:
                raise ExceptionGroup("station runtime startup failed", [error, shutdown_error]) from error
            raise
    async def stop(self) -> None:
        if self._state in {RuntimeState.CREATED, RuntimeState.STOPPED}:
            self._state = RuntimeState.STOPPED
            return
        if self._state is not RuntimeState.RUNNING:
            raise RuntimeError(f"runtime cannot stop from {self._state}")
        self._state = RuntimeState.STOPPING
        errors: list[Exception] = []
        try:
            await self._events.publish(StationEvent("station.runtime.stopping", {"station_id": self._context.station_id}))
        except Exception as error:
            errors.append(error)
        try:
            await self._supervisor.stop_all()
        except Exception as error:
            errors.append(error)
        self._state = RuntimeState.FAILED if errors else RuntimeState.STOPPED
        if errors:
            raise ExceptionGroup("station runtime shutdown failed", errors)

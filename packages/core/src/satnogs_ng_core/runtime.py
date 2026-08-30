from __future__ import annotations
from enum import StrEnum
from pathlib import Path
from typing import Mapping

from satnogs_ng_addon_sdk import RuntimeContext, StationEvent

from .discovery import discover_addons
from .event_bus import EventBus
from .native_gr4 import NativeGr4Service, NativeGr4State
from .network_planning import NetworkPlanningService, NetworkPlanningState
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
    def __init__(self, station_id: int, data_dir: Path, configuration: Mapping[str, object] | None = None, native_gr4: NativeGr4Service | None = None, network_planning: NetworkPlanningService | None = None) -> None:
        self._events = EventBus()
        self._registry: AddonRegistry = discover_addons()
        self._supervisor = AddonSupervisor(self._registry)
        self._context = RuntimeContext(station_id, data_dir, self._events, configuration or {})
        self._native_gr4 = native_gr4 or NativeGr4Service.from_environment()
        self._network_planning = network_planning
        self._state = RuntimeState.CREATED
    @property
    def state(self) -> RuntimeState:
        return self._state
    @property
    def events(self) -> EventBus:
        return self._events
    @property
    def native_gr4_state(self) -> NativeGr4State:
        return self._native_gr4.state
    @property
    def network_planning_state(self) -> NetworkPlanningState | None:
        if self._network_planning is None:
            return None
        return self._network_planning.state
    @property
    def addon_names(self) -> tuple[str, ...]:
        return tuple(manifest.name for manifest in self._registry.manifests())
    async def start(self) -> None:
        if self._state not in {RuntimeState.CREATED, RuntimeState.STOPPED}:
            raise RuntimeError(f"runtime cannot start from {self._state}")
        self._state = RuntimeState.STARTING
        try:
            await self._native_gr4.start()
            await self._supervisor.start_all(self._context)
            if self._network_planning is not None:
                await self._network_planning.start()
            self._state = RuntimeState.RUNNING
            await self._events.publish(StationEvent("station.runtime.started", {"station_id": self._context.station_id, "addons": self.addon_names, "native_gr4": self.native_gr4_state}))
        except Exception as error:
            cleanup_errors: list[Exception] = []
            if self._network_planning is not None and self._network_planning.state in {NetworkPlanningState.RUNNING, NetworkPlanningState.FAILED}:
                try:
                    await self._network_planning.stop()
                except Exception as cleanup_error:
                    cleanup_errors.append(cleanup_error)
            try:
                await self._supervisor.stop_all()
            except Exception as cleanup_error:
                cleanup_errors.append(cleanup_error)
            if self._native_gr4.state is NativeGr4State.RUNNING:
                try:
                    await self._native_gr4.stop()
                except Exception as cleanup_error:
                    cleanup_errors.append(cleanup_error)
            self._state = RuntimeState.FAILED
            if cleanup_errors:
                raise ExceptionGroup("station runtime startup failed", [error, *cleanup_errors]) from error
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
        if self._network_planning is not None:
            try:
                await self._network_planning.stop()
            except Exception as error:
                errors.append(error)
        try:
            await self._supervisor.stop_all()
        except Exception as error:
            errors.append(error)
        try:
            await self._native_gr4.stop()
        except Exception as error:
            errors.append(error)
        self._state = RuntimeState.FAILED if errors else RuntimeState.STOPPED
        if errors:
            raise ExceptionGroup("station runtime shutdown failed", errors)

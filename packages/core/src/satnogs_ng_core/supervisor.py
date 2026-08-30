from __future__ import annotations

from satnogs_ng_addon_sdk import Addon, RuntimeContext

from .registry import AddonRegistry

class AddonSupervisor:
    def __init__(self, registry: AddonRegistry) -> None:
        self._registry = registry
        self._started: list[Addon] = []

    @property
    def started_names(self) -> tuple[str, ...]:
        return tuple(addon.manifest.name for addon in self._started)

    async def start_all(self, context: RuntimeContext) -> None:
        if self._started:
            raise RuntimeError("add-ons are already started")
        try:
            for addon in self._registry:
                await addon.start(context)
                self._started.append(addon)
        except Exception as startup_error:
            rollback_errors = await self._stop_started()
            raise ExceptionGroup("add-on startup failed", [startup_error, *rollback_errors]) from startup_error

    async def stop_all(self) -> None:
        errors = await self._stop_started()
        if errors:
            raise ExceptionGroup("add-on shutdown failed", errors)

    async def _stop_started(self) -> list[Exception]:
        errors: list[Exception] = []
        while self._started:
            addon = self._started.pop()
            try:
                await addon.stop()
            except Exception as error:
                errors.append(error)
        return errors

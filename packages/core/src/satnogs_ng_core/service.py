from __future__ import annotations
import asyncio
import signal

from .runtime import RuntimeState, StationRuntime

class StationService:
    def __init__(self, runtime: StationRuntime) -> None:
        self._runtime = runtime
        self._loop: asyncio.AbstractEventLoop | None = None
        self._stop_requested: asyncio.Event | None = None
    def request_stop(self) -> None:
        loop = self._loop
        requested = self._stop_requested
        if loop is not None and requested is not None:
            loop.call_soon_threadsafe(requested.set)
    async def run(self) -> RuntimeState:
        if self._stop_requested is not None:
            raise RuntimeError("station service is already running")
        self._loop = asyncio.get_running_loop()
        self._stop_requested = asyncio.Event()
        watched = (signal.SIGINT, signal.SIGTERM)
        for watched_signal in watched:
            self._loop.add_signal_handler(watched_signal, self.request_stop)
        try:
            await self._runtime.start()
            await self._stop_requested.wait()
        finally:
            try:
                if self._runtime.state is RuntimeState.RUNNING:
                    await self._runtime.stop()
            finally:
                for watched_signal in watched:
                    self._loop.remove_signal_handler(watched_signal)
                self._stop_requested = None
                self._loop = None
        return self._runtime.state

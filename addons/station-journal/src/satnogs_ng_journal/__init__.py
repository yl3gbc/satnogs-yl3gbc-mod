from __future__ import annotations
import asyncio
import json
import os
from pathlib import Path
from typing import Mapping

from satnogs_ng_addon_sdk import AddonManifest, AddonState, EventBroker, EventSubscription, RuntimeContext, StationEvent

class StationJournal:
    _manifest = AddonManifest(name="journal", version="0.1.0.dev0", capabilities=("journal.observations", "journal.signal_delta", "journal.artifacts"))
    def __init__(self) -> None:
        self._state = AddonState.CREATED
        self._directory: Path | None = None
        self._broker: EventBroker | None = None
        self._subscription: EventSubscription | None = None
        self._lock = asyncio.Lock()
    @property
    def manifest(self) -> AddonManifest:
        return self._manifest
    @property
    def state(self) -> AddonState:
        return self._state
    async def start(self, context: RuntimeContext) -> None:
        if self._state not in {AddonState.CREATED, AddonState.STOPPED}:
            raise RuntimeError(f"journal cannot start from {self._state}")
        self._state = AddonState.STARTING
        try:
            self._directory = context.data_dir / "journal"
            await asyncio.to_thread(self._directory.mkdir, parents=True, exist_ok=True)
            self._broker = context.events
            self._subscription = self._broker.subscribe("*", self._persist_event)
        except Exception:
            self._state = AddonState.FAILED
            raise
        self._state = AddonState.RUNNING
    async def append(self, event_type: str, payload: Mapping[str, object]) -> None:
        if not event_type.strip():
            raise ValueError("event_type must not be empty")
        broker = self._broker
        if self._state is not AddonState.RUNNING or broker is None:
            raise RuntimeError("journal is not running")
        await broker.publish(StationEvent(event_type, payload))
    async def _persist_event(self, event: StationEvent) -> None:
        async with self._lock:
            if self._state is not AddonState.RUNNING or self._directory is None:
                return
            line = json.dumps(event.to_record(), ensure_ascii=False, separators=(",", ":")) + "\n"
            path = self._directory / f"{event.occurred_at:%Y-%m-%d}.jsonl"
            await asyncio.to_thread(_append_line, path, line)
    async def stop(self) -> None:
        async with self._lock:
            if self._state in {AddonState.CREATED, AddonState.STOPPED}:
                self._state = AddonState.STOPPED
                return
            if self._state is not AddonState.RUNNING:
                raise RuntimeError(f"journal cannot stop from {self._state}")
            self._state = AddonState.STOPPING
            if self._broker is not None and self._subscription is not None:
                self._broker.unsubscribe(self._subscription)
            self._subscription = None
            self._broker = None
            self._state = AddonState.STOPPED
def _append_line(path: Path, line: str) -> None:
    with path.open("a", encoding="utf-8") as stream:
        stream.write(line)
        stream.flush()
        os.fsync(stream.fileno())

def addon_factory() -> StationJournal:
    return StationJournal()

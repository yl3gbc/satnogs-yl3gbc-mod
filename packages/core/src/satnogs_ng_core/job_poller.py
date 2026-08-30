from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Mapping
from dataclasses import dataclass
from types import MappingProxyType

from .network import SatnogsNetworkClient

@dataclass(frozen=True, slots=True)
class JobDelta:
    jobs: tuple[Mapping[str, object], ...]
    added: tuple[int, ...]
    updated: tuple[int, ...]
    removed: tuple[int, ...]

class NetworkJobPoller:
    def __init__(self, client: SatnogsNetworkClient, interval: float = 60.0) -> None:
        if interval <= 0:
            raise ValueError("polling interval must be positive")
        self._client = client
        self._interval = interval
        self._jobs: dict[int, Mapping[str, object]] = {}

    @property
    def jobs(self) -> tuple[Mapping[str, object], ...]:
        return tuple(self._jobs[key] for key in sorted(self._jobs))

    async def poll_once(self) -> JobDelta:
        received = await self._client.fetch_jobs_async()
        fresh = {int(job["id"]): MappingProxyType(dict(job)) for job in received}
        previous = self._jobs
        added = tuple(sorted(fresh.keys() - previous.keys()))
        removed = tuple(sorted(previous.keys() - fresh.keys()))
        updated = tuple(sorted(key for key in fresh.keys() & previous.keys() if fresh[key] != previous[key]))
        self._jobs = fresh
        return JobDelta(self.jobs, added, updated, removed)

    async def watch(self, stop: asyncio.Event) -> AsyncIterator[JobDelta]:
        while not stop.is_set():
            yield await self.poll_once()
            try:
                await asyncio.wait_for(stop.wait(), timeout=self._interval)
            except TimeoutError:
                pass

from __future__ import annotations

import asyncio
from enum import StrEnum

from .job_poller import JobDelta, NetworkJobPoller
from .observation_execution import LockedObservationExecutor, ObservationExecutionMode
from .observation_schedule import ObservationSchedule

class NetworkPlanningState(StrEnum):
    CREATED = "created"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    STOPPED = "stopped"
    FAILED = "failed"

class NetworkPlanningService:
    def __init__(self, poller: NetworkJobPoller, schedule: ObservationSchedule | None = None) -> None:
        self._poller = poller
        self._schedule = schedule or ObservationSchedule()
        self._executor = LockedObservationExecutor()
        self._state = NetworkPlanningState.CREATED
        self._last_delta: JobDelta | None = None
        self._stop: asyncio.Event | None = None
        self._ready: asyncio.Event | None = None
        self._task: asyncio.Task[None] | None = None

    @property
    def state(self) -> NetworkPlanningState:
        return self._state

    @property
    def schedule(self) -> ObservationSchedule:
        return self._schedule

    @property
    def last_delta(self) -> JobDelta | None:
        return self._last_delta
    @property
    def execution_mode(self) -> ObservationExecutionMode:
        return self._executor.mode

    async def execute(self, job_id: int) -> None:
        job = next((item for item in self._schedule.jobs if item.id == job_id), None)
        if job is None:
            raise KeyError(f"unknown observation job: {job_id}")
        await self._executor.execute(job)


    async def _run(self) -> None:
        assert self._stop is not None and self._ready is not None
        try:
            async for delta in self._poller.watch(self._stop):
                self._schedule.reconcile(delta.jobs)
                self._last_delta = delta
                if self._state is NetworkPlanningState.STARTING:
                    self._state = NetworkPlanningState.RUNNING
                    self._ready.set()
        except Exception:
            self._state = NetworkPlanningState.FAILED
            self._ready.set()
            raise

    async def start(self) -> None:
        if self._state not in {NetworkPlanningState.CREATED, NetworkPlanningState.STOPPED}:
            raise RuntimeError(f"network planning cannot start from {self._state}")
        self._state = NetworkPlanningState.STARTING
        self._stop = asyncio.Event()
        self._ready = asyncio.Event()
        self._task = asyncio.create_task(self._run(), name="satnogs-network-planning")
        await self._ready.wait()
        if self._state is NetworkPlanningState.FAILED:
            task = self._task
            assert task is not None
            try:
                await task
            finally:
                self._clear_task()

    def _clear_task(self) -> None:
        self._stop = None
        self._ready = None
        self._task = None

    async def stop(self) -> None:
        if self._state in {NetworkPlanningState.CREATED, NetworkPlanningState.STOPPED}:
            self._state = NetworkPlanningState.STOPPED
            return
        task = self._task
        if self._state is NetworkPlanningState.FAILED:
            try:
                if task is not None:
                    await task
            finally:
                self._clear_task()
            return
        if self._state is not NetworkPlanningState.RUNNING or self._stop is None or task is None:
            raise RuntimeError(f"network planning cannot stop from {self._state}")
        self._state = NetworkPlanningState.STOPPING
        self._stop.set()
        try:
            await task
        except Exception:
            self._state = NetworkPlanningState.FAILED
            raise
        else:
            self._state = NetworkPlanningState.STOPPED
        finally:
            self._clear_task()

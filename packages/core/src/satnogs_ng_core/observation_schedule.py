from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime

from .observation_job import ObservationJob, ObservationJobError

@dataclass(frozen=True, slots=True)
class ScheduleDelta:
    jobs: tuple[ObservationJob, ...]
    added: tuple[int, ...]
    updated: tuple[int, ...]
    removed: tuple[int, ...]

class ObservationSchedule:
    def __init__(self) -> None:
        self._jobs: dict[int, ObservationJob] = {}

    @property
    def jobs(self) -> tuple[ObservationJob, ...]:
        return tuple(sorted(self._jobs.values(), key=lambda job: (job.start, job.id)))

    def reconcile(self, values: Iterable[Mapping[str, object]]) -> ScheduleDelta:
        fresh: dict[int, ObservationJob] = {}
        for values_item in values:
            job = ObservationJob.from_mapping(values_item)
            if job.id in fresh:
                raise ObservationJobError(f"duplicate observation job id: {job.id}")
            fresh[job.id] = job
        previous = self._jobs
        added = tuple(sorted(fresh.keys() - previous.keys()))
        removed = tuple(sorted(previous.keys() - fresh.keys()))
        updated = tuple(sorted(key for key in fresh.keys() & previous.keys() if fresh[key] != previous[key]))
        self._jobs = fresh
        return ScheduleDelta(self.jobs, added, updated, removed)

    def active(self, at: datetime) -> tuple[ObservationJob, ...]:
        if at.tzinfo is None:
            raise ValueError("schedule time must contain a timezone")
        return tuple(job for job in self.jobs if job.start <= at < job.end)

    def upcoming(self, at: datetime) -> tuple[ObservationJob, ...]:
        if at.tzinfo is None:
            raise ValueError("schedule time must contain a timezone")
        return tuple(job for job in self.jobs if job.start > at)

    def next_job(self, at: datetime) -> ObservationJob | None:
        upcoming = self.upcoming(at)
        return upcoming[0] if upcoming else None

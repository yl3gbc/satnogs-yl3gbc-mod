from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Mapping

from .events import EventBroker
@dataclass(frozen=True, slots=True)
class RuntimeContext:
    station_id: int
    data_dir: Path
    events: EventBroker
    configuration: Mapping[str, object] = field(default_factory=dict)
    def __post_init__(self) -> None:
        if self.station_id <= 0:
            raise ValueError("station_id must be a positive integer")
        if not self.data_dir.is_absolute():
            raise ValueError("data_dir must be an absolute path")
        if not isinstance(self.events, EventBroker):
            raise TypeError("events must implement the EventBroker protocol")
        object.__setattr__(self, "configuration", MappingProxyType(dict(self.configuration)))

from __future__ import annotations
import math
import re
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from types import MappingProxyType
from typing import Protocol, runtime_checkable
from uuid import UUID, uuid7

_TOPIC = re.compile(r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+")
type JsonScalar = str | int | float | bool | None
type JsonValue = JsonScalar | tuple[JsonValue, ...] | Mapping[str, JsonValue]

def _freeze(value: object) -> JsonValue:
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("event payload contains a non-finite number")
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Mapping):
        if not all(isinstance(key, str) for key in value):
            raise TypeError("event payload keys must be strings")
        return MappingProxyType({key: _freeze(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(item) for item in value)
    raise TypeError(f"unsupported event payload value: {type(value).__name__}")

def _thaw(value: JsonValue) -> object:
    if isinstance(value, Mapping):
        return {key: _thaw(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_thaw(item) for item in value]
    return value

@dataclass(frozen=True, slots=True)
class StationEvent:
    topic: str
    payload: Mapping[str, object]
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    event_id: UUID = field(default_factory=uuid7)
    schema_version: int = 1
    def __post_init__(self) -> None:
        if _TOPIC.fullmatch(self.topic) is None:
            raise ValueError(f"invalid event topic: {self.topic!r}")
        if self.occurred_at.tzinfo is None or self.occurred_at.utcoffset() is None:
            raise ValueError("occurred_at must be timezone-aware")
        if self.schema_version <= 0:
            raise ValueError("schema_version must be positive")
        object.__setattr__(self, "occurred_at", self.occurred_at.astimezone(UTC))
        object.__setattr__(self, "payload", _freeze(self.payload))
    def to_record(self) -> dict[str, object]:
        return {"event_id": str(self.event_id), "topic": self.topic, "occurred_at": self.occurred_at.isoformat(), "schema_version": self.schema_version, "payload": _thaw(self.payload)}

type EventHandler = Callable[[StationEvent], Awaitable[None]]

@runtime_checkable
class EventSubscription(Protocol):
    @property
    def pattern(self) -> str: ...
    @property
    def identifier(self) -> UUID: ...

@runtime_checkable
class EventBroker(Protocol):
    def subscribe(self, pattern: str, handler: EventHandler) -> EventSubscription: ...
    def unsubscribe(self, subscription: EventSubscription) -> bool: ...
    async def publish(self, event: StationEvent) -> None: ...

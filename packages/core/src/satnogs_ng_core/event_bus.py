from __future__ import annotations
import re
from dataclasses import dataclass, field
from threading import RLock
from uuid import UUID, uuid7

from satnogs_ng_addon_sdk import EventHandler, EventSubscription, StationEvent

_PATTERN = re.compile(r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*(?:\.\*)?")

@dataclass(frozen=True, slots=True)
class Subscription:
    pattern: str
    identifier: UUID = field(default_factory=uuid7)

class EventBus:
    def __init__(self) -> None:
        self._subscriptions: dict[UUID, tuple[Subscription, EventHandler]] = {}
        self._lock = RLock()
    @property
    def subscriber_count(self) -> int:
        with self._lock:
            return len(self._subscriptions)
    def subscribe(self, pattern: str, handler: EventHandler) -> Subscription:
        if pattern != "*" and _PATTERN.fullmatch(pattern) is None:
            raise ValueError(f"invalid subscription pattern: {pattern!r}")
        if not callable(handler):
            raise TypeError("event handler must be callable")
        subscription = Subscription(pattern)
        with self._lock:
            self._subscriptions[subscription.identifier] = (subscription, handler)
        return subscription
    def unsubscribe(self, subscription: EventSubscription) -> bool:
        with self._lock:
            return self._subscriptions.pop(subscription.identifier, None) is not None
    async def publish(self, event: StationEvent) -> None:
        with self._lock:
            subscriptions = tuple(self._subscriptions.values())
        errors: list[Exception] = []
        for subscription, handler in subscriptions:
            if not _matches(subscription.pattern, event.topic):
                continue
            try:
                await handler(event)
            except Exception as error:
                error.add_note(f"subscriber={subscription.identifier} pattern={subscription.pattern!r} topic={event.topic!r}")
                errors.append(error)
        if errors:
            raise ExceptionGroup(f"event delivery failed for {event.topic!r}", errors)
def _matches(pattern: str, topic: str) -> bool:
    if pattern == "*":
        return True
    if pattern.endswith(".*"):
        return topic.startswith(pattern[:-1])
    return pattern == topic

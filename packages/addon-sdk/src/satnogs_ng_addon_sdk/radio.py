from __future__ import annotations
import math
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Protocol, runtime_checkable

_IDENTIFIER = re.compile(r"[a-z][a-z0-9_-]*")
_ARGUMENT_KEY = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")

@dataclass(frozen=True, slots=True)
class ReceiverDescriptor:
    identifier: str
    driver: str
    model: str
    architectures: tuple[str, ...]
    device_arguments: Mapping[str, str] = field(default_factory=dict)
    def __post_init__(self) -> None:
        if _IDENTIFIER.fullmatch(self.identifier) is None:
            raise ValueError(f"invalid receiver identifier: {self.identifier!r}")
        if _IDENTIFIER.fullmatch(self.driver) is None:
            raise ValueError(f"invalid SoapySDR driver: {self.driver!r}")
        if not self.model.strip() or not self.architectures:
            raise ValueError("receiver model and architectures must not be empty")
        arguments = dict(self.device_arguments)
        if any(_ARGUMENT_KEY.fullmatch(key) is None for key in arguments):
            raise ValueError("invalid SoapySDR argument key")
        if any(not value or "," in value or "\n" in value for value in arguments.values()):
            raise ValueError("invalid SoapySDR argument value")
        object.__setattr__(self, "device_arguments", MappingProxyType(arguments))
    def soapy_device(self) -> str:
        values = [f"driver={self.driver}"]
        values.extend(f"{key}={value}" for key, value in sorted(self.device_arguments.items()))
        return ",".join(values)

@dataclass(frozen=True, slots=True)
class ReceiverRequest:
    center_frequency_hz: int
    sample_rate_hz: int
    bandwidth_hz: int | None = None
    gain_db: float | None = None
    frequency_correction_ppm: float = 0.0
    antenna: str | None = None
    def __post_init__(self) -> None:
        if self.center_frequency_hz <= 0 or self.sample_rate_hz <= 0:
            raise ValueError("frequency and sample rate must be positive")
        if self.bandwidth_hz is not None and self.bandwidth_hz <= 0:
            raise ValueError("bandwidth must be positive")
        if self.gain_db is not None and not math.isfinite(self.gain_db):
            raise ValueError("gain must be finite")
        if not math.isfinite(self.frequency_correction_ppm):
            raise ValueError("frequency correction must be finite")
        if self.antenna is not None and not self.antenna.strip():
            raise ValueError("antenna must not be empty")

@runtime_checkable
class ReceiverBackend(Protocol):
    @property
    def descriptor(self) -> ReceiverDescriptor: ...
    def validate(self, request: ReceiverRequest) -> None: ...

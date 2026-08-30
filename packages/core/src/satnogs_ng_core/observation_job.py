from __future__ import annotations

import math

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from types import MappingProxyType

class ObservationJobError(ValueError):
    pass

def _time(name: str, value: object) -> datetime:
    if not isinstance(value, str):
        raise ObservationJobError(f"{name} must be an ISO timestamp")
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise ObservationJobError(f"{name} must be an ISO timestamp") from error
    if result.tzinfo is None:
        raise ObservationJobError(f"{name} must contain a timezone")
    return result

def _nonnegative_number(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ObservationJobError(f"{name} must be numeric")
    result = float(value)
    if not math.isfinite(result) or result < 0:
        raise ObservationJobError(f"{name} must be finite and non-negative")
    return result

def _positive_integer(name: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ObservationJobError(f"{name} must be a positive integer")
    return value

@dataclass(frozen=True, slots=True)
class ObservationJob:
    id: int
    start: datetime
    end: datetime
    frequency: int
    baud: float
    mode: str
    norad_cat_id: int
    tle: tuple[str, str, str]
    raw: Mapping[str, object] = field(repr=False)

    @classmethod
    def from_mapping(cls, values: Mapping[str, object]) -> "ObservationJob":
        required = ("id", "start", "end", "frequency", "mode", "norad_cat_id", "tle0", "tle1", "tle2")
        missing = tuple(name for name in required if name not in values)
        if missing:
            raise ObservationJobError(f"missing observation job fields: {', '.join(missing)}")
        start = _time("start", values["start"])
        end = _time("end", values["end"])
        if end <= start:
            raise ObservationJobError("observation end must be after start")
        mode = values["mode"]
        if not isinstance(mode, str) or not mode.strip():
            raise ObservationJobError("mode must not be empty")
        tle = (values["tle0"], values["tle1"], values["tle2"])
        if any(not isinstance(line, str) or not line.strip() for line in tle) or not tle[1].startswith("1 ") or not tle[2].startswith("2 "):
            raise ObservationJobError("invalid observation TLE")
        return cls(_positive_integer("id", values["id"]), start, end, _positive_integer("frequency", values["frequency"]), _nonnegative_number("baud", values.get("baud", 0)), mode, _positive_integer("norad_cat_id", values["norad_cat_id"]), tle, MappingProxyType(dict(values)))

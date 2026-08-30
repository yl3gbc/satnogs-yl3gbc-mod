from __future__ import annotations

import json
import re
from types import MappingProxyType
from typing import Mapping

_KEY = re.compile(r"[A-Z][A-Z0-9_]*")

class StationEnvironmentError(ValueError):
    pass

def _decode(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"\"", "'"}:
        if value[0] == "'":
            return value[1:-1]
        return str(json.loads(value))
    return value

def parse_env(text: str) -> Mapping[str, str]:
    values: dict[str, str] = {}
    for number, raw_line in enumerate(text.splitlines(), 1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        key, separator, encoded = line.partition("=")
        key = key.strip()
        if not separator or _KEY.fullmatch(key) is None:
            raise StationEnvironmentError(f"invalid ENV assignment on line {number}")
        value = _decode(encoded.strip())
        if not value:
            raise StationEnvironmentError(f"active ENV value must not be empty on line {number}: {key}")
        if key in values:
            raise StationEnvironmentError(f"duplicate active ENV variable on line {number}: {key}")
        values[key] = value
    return MappingProxyType(values)

def load_env(path: Path) -> Mapping[str, str]:
    return parse_env(path.read_text(encoding="utf-8"))

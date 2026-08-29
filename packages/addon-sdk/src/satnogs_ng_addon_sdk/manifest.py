from __future__ import annotations
from dataclasses import dataclass
API_VERSION = 1
@dataclass(frozen=True, slots=True)
class AddonManifest:
    name: str
    version: str
    api_version: int = API_VERSION
    capabilities: tuple[str, ...] = ()
    def __post_init__(self) -> None:
        if not self.name.strip() or not self.version.strip():
            raise ValueError("add-on name and version must not be empty")
        if self.api_version != API_VERSION:
            raise ValueError(f"unsupported add-on API version: {self.api_version}")

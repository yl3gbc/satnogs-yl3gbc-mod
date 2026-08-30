from __future__ import annotations
from types import MappingProxyType
from typing import Iterator, Mapping

from satnogs_ng_addon_sdk import Addon, AddonManifest

class AddonRegistry:
    def __init__(self) -> None:
        self._addons: dict[str, Addon] = {}

    def register(self, addon: Addon) -> None:
        if not isinstance(addon, Addon):
            raise TypeError("add-on does not implement the Addon protocol")
        name = addon.manifest.name
        if name in self._addons:
            raise ValueError(f"add-on already registered: {name}")
        self._addons[name] = addon

    def get(self, name: str) -> Addon:
        return self._addons[name]

    def manifests(self) -> tuple[AddonManifest, ...]:
        return tuple(addon.manifest for addon in self._addons.values())

    def snapshot(self) -> Mapping[str, Addon]:
        return MappingProxyType(dict(self._addons))

    def __iter__(self) -> Iterator[Addon]:
        return iter(tuple(self._addons.values()))

    def __len__(self) -> int:
        return len(self._addons)

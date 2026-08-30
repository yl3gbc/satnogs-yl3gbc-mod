from __future__ import annotations
from collections.abc import Callable
from importlib.metadata import EntryPoint, entry_points

from satnogs_ng_addon_sdk import Addon
from .registry import AddonRegistry

ADDON_ENTRY_POINT_GROUP = "satnogs_ng.addons"
type AddonFactory = Callable[[], Addon]

class AddonDiscoveryError(RuntimeError):
    pass

def _load(entry_point: EntryPoint) -> Addon:
    factory = entry_point.load()
    if not callable(factory):
        raise TypeError(f"add-on entry point is not callable: {entry_point.name}")
    return factory()

def discover_addons(group: str = ADDON_ENTRY_POINT_GROUP) -> AddonRegistry:
    registry = AddonRegistry()
    for entry_point in sorted(entry_points(group=group), key=lambda item: (item.name, item.value)):
        try:
            registry.register(_load(entry_point))
        except Exception as error:
            message = f"cannot load add-on {entry_point.name!r} from {entry_point.value!r}"
            raise AddonDiscoveryError(message) from error
    return registry

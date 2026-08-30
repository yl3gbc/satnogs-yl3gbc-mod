from __future__ import annotations
import asyncio
import platform
import shutil
import subprocess

from satnogs_ng_addon_sdk import AddonManifest, AddonState, ReceiverDescriptor, ReceiverRequest, RuntimeContext, StationEvent

class Rsp1aAddon:
    _manifest = AddonManifest(name="receiver-rsp1a", version="0.1.0.dev0", capabilities=("receiver.sdrplay.rsp1a", "receiver.soapy"))
    _descriptor = ReceiverDescriptor(identifier="rsp1a", driver="sdrplay", model="SDRplay RSP1A", architectures=("x86_64",))
    def __init__(self) -> None:
        self._state = AddonState.CREATED
        self._available = False
    @property
    def manifest(self) -> AddonManifest:
        return self._manifest
    @property
    def state(self) -> AddonState:
        return self._state
    @property
    def descriptor(self) -> ReceiverDescriptor:
        return self._descriptor
    @property
    def available(self) -> bool:
        return self._available
    def validate(self, request: ReceiverRequest) -> None:
        if not self._available:
            raise RuntimeError("SDRplay RSP1A is not available")
    async def start(self, context: RuntimeContext) -> None:
        if self._state not in {AddonState.CREATED, AddonState.STOPPED}:
            raise RuntimeError(f"RSP1A add-on cannot start from {self._state}")
        self._state = AddonState.STARTING
        try:
            result = await asyncio.to_thread(_probe, self._descriptor)
            self._available = bool(result["available"])
            self._state = AddonState.RUNNING
            topic = "receiver.available" if self._available else "receiver.unavailable"
            await context.events.publish(StationEvent(topic, result))
        except Exception:
            self._state = AddonState.FAILED
            raise
    async def stop(self) -> None:
        if self._state in {AddonState.CREATED, AddonState.STOPPED}:
            self._state = AddonState.STOPPED
            return
        if self._state is not AddonState.RUNNING:
            raise RuntimeError(f"RSP1A add-on cannot stop from {self._state}")
        self._state = AddonState.STOPPING
        self._available = False
        self._state = AddonState.STOPPED

def _probe(descriptor: ReceiverDescriptor) -> dict[str, object]:
    machine = platform.machine()
    if machine not in descriptor.architectures:
        return {"available": False, "receiver": descriptor.identifier, "reason": "unsupported-architecture", "machine": machine}
    utility = shutil.which("SoapySDRUtil")
    if utility is None:
        return {"available": False, "receiver": descriptor.identifier, "reason": "soapysdrutil-not-found", "machine": machine}
    try:
        completed = subprocess.run((utility, "--find=driver=sdrplay"), check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
    except subprocess.TimeoutExpired:
        return {"available": False, "receiver": descriptor.identifier, "reason": "probe-timeout", "machine": machine}
    output = (completed.stdout + "\n" + completed.stderr).strip()
    available = completed.returncode == 0 and "sdrplay" in output.lower() and "no devices found" not in output.lower()
    return {"available": available, "receiver": descriptor.identifier, "soapy_device": descriptor.soapy_device(), "reason": "detected" if available else "not-detected", "machine": machine, "returncode": completed.returncode, "diagnostic": output[-2000:]}

def addon_factory() -> Rsp1aAddon:
    return Rsp1aAddon()

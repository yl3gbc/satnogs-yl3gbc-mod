from __future__ import annotations
import asyncio
import os
import platform
import re
import shutil
import subprocess
from pathlib import Path

from satnogs_ng_addon_sdk import AddonManifest, AddonState, ReceiverDescriptor, ReceiverRequest, RuntimeContext, StationEvent

class SdrplayReceiverAddon:
    _manifest = AddonManifest(name="receiver-sdrplay", version="0.1.0.dev0", capabilities=("receiver.sdrplay.original", "receiver.soapy"))
    _descriptor = ReceiverDescriptor(identifier="sdrplay", driver="sdrplay", model="SDRplay RSP family", architectures=("x86_64", "aarch64", "armv7l"))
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
            raise RuntimeError("SDRplay RSP receiver is not available")
    async def start(self, context: RuntimeContext) -> None:
        if self._state not in {AddonState.CREATED, AddonState.STOPPED}:
            raise RuntimeError(f"SDRplay add-on cannot start from {self._state}")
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
            raise RuntimeError(f"SDRplay add-on cannot stop from {self._state}")
        self._state = AddonState.STOPPING
        self._available = False
        self._state = AddonState.STOPPED

def _sanitize_diagnostic(value: str) -> str:
    value = re.sub(
        r"(?i)((?:serial(?: number)?|serno)\s*[=:]\s*)[^\s,]+",
        r"\1<REDACTED>",
        value,
    )
    return re.sub(
        r"(?im)^(\s*label\s*=\s*SDRplay.*?\bRSP[A-Za-z0-9-]*)\s+\S+\s*$",
        r"\1 <REDACTED>",
        value,
    )

def _find_soapysdrutil() -> str | None:
    candidate = Path(__file__).resolve().parents[4] / "toolchains/prefix/soapysdr/bin/SoapySDRUtil"
    if candidate.is_file() and os.access(candidate, os.X_OK):
        return str(candidate)
    return shutil.which("SoapySDRUtil")

def _probe(descriptor: ReceiverDescriptor) -> dict[str, object]:
    machine = platform.machine()
    if machine not in descriptor.architectures:
        return {"available": False, "receiver": descriptor.identifier, "reason": "unsupported-architecture", "machine": machine}
    utility = _find_soapysdrutil()
    if utility is None:
        return {"available": False, "receiver": descriptor.identifier, "reason": "soapysdrutil-not-found", "machine": machine}
    try:
        completed = subprocess.run((utility, "--find=driver=sdrplay"), check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
    except subprocess.TimeoutExpired:
        return {"available": False, "receiver": descriptor.identifier, "reason": "probe-timeout", "machine": machine}
    output = _sanitize_diagnostic((completed.stdout + "\n" + completed.stderr).strip())
    available = completed.returncode == 0 and "sdrplay" in output.lower() and "no devices found" not in output.lower()
    return {"available": available, "receiver": descriptor.identifier, "soapy_device": descriptor.soapy_device(), "reason": "detected" if available else "not-detected", "machine": machine, "returncode": completed.returncode, "diagnostic": output[-2000:]}

def addon_factory() -> SdrplayReceiverAddon:
    return SdrplayReceiverAddon()

from __future__ import annotations
import asyncio
import os
from enum import StrEnum
from pathlib import Path

class NativeGr4State(StrEnum):
    CREATED = "created"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    STOPPED = "stopped"
    FAILED = "failed"

class NativeGr4Service:
    def __init__(self, executable: Path, startup_timeout: float = 10.0) -> None:
        self._executable = executable
        self._startup_timeout = startup_timeout
        self._process: asyncio.subprocess.Process | None = None
        self._state = NativeGr4State.CREATED
    @property
    def state(self) -> NativeGr4State:
        return self._state
    @property
    def executable(self) -> Path:
        return self._executable
    @classmethod
    def from_environment(cls, variable: str = "SATNOGS_GR4_EXECUTABLE") -> "NativeGr4Service":
        value = os.environ.get(variable)
        if value is None or not value.strip():
            raise RuntimeError(f"required environment variable is not configured: {variable}")
        return cls(Path(value).expanduser().resolve())
    async def start(self) -> None:
        if self._state not in {NativeGr4State.CREATED, NativeGr4State.STOPPED}:
            raise RuntimeError(f"GR4 native service cannot start from {self._state}")
        if not self._executable.is_absolute() or not self._executable.is_file() or not os.access(self._executable, os.X_OK):
            raise FileNotFoundError(f"GR4 native executable is unavailable: {self._executable}")
        self._state = NativeGr4State.STARTING
        try:
            self._process = await asyncio.create_subprocess_exec(str(self._executable), "--service", stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
            assert self._process.stdout is not None
            ready = await asyncio.wait_for(self._process.stdout.readline(), self._startup_timeout)
            if ready.decode("utf-8", errors="replace").strip() != "SATNOGS_GR4_CORE: READY":
                raise RuntimeError(f"unexpected GR4 native startup response: {ready!r}")
        except Exception:
            await self._terminate()
            self._state = NativeGr4State.FAILED
            raise
        self._state = NativeGr4State.RUNNING
    async def stop(self) -> None:
        if self._state in {NativeGr4State.CREATED, NativeGr4State.STOPPED}:
            self._state = NativeGr4State.STOPPED
            return
        if self._state is not NativeGr4State.RUNNING or self._process is None:
            raise RuntimeError(f"GR4 native service cannot stop from {self._state}")
        self._state = NativeGr4State.STOPPING
        process = self._process
        if process.returncode is None:
            process.terminate()
        await asyncio.wait_for(process.wait(), self._startup_timeout)
        assert process.stdout is not None
        output = (await process.stdout.read()).decode("utf-8", errors="replace").splitlines()
        if process.returncode != 0 or "SATNOGS_GR4_CORE: STOPPED" not in output:
            self._state = NativeGr4State.FAILED
            raise RuntimeError(f"GR4 native shutdown failed: code={process.returncode} output={output!r}")
        self._process = None
        self._state = NativeGr4State.STOPPED
    async def _terminate(self) -> None:
        process = self._process
        if process is not None and process.returncode is None:
            process.terminate()
            try:
                await asyncio.wait_for(process.wait(), self._startup_timeout)
            except TimeoutError:
                process.kill()
                await process.wait()
        self._process = None

#!/usr/bin/env python3
from __future__ import annotations

import argparse
import getpass
import os
import subprocess
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_TEMPLATE = _ROOT / "systemd/satnogs-ng-sdrplay-api.service.in"
_RUNTIME = _ROOT / "toolchains/runtime/sdrplay-api"
_OUTPUT = _ROOT / "toolchains/runtime/systemd/satnogs-ng-sdrplay-api.service"

def _regular_elf(path: Path, executable: bool = False) -> None:
    if not path.is_file() or path.is_symlink():
        raise RuntimeError(f"required independent runtime file is missing: {path}")
    if executable and not os.access(path, os.X_OK):
        raise RuntimeError(f"runtime file is not executable: {path}")
    if path.read_bytes()[:4] != b"\x7fELF":
        raise RuntimeError(f"runtime file is not ELF: {path}")

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render the persistent SatNOGS-NG SDRplay API systemd unit"
    )
    parser.add_argument("--user", default=getpass.getuser())
    options = parser.parse_args()

    if not options.user.strip():
        parser.error("service user must not be empty")

    service = _RUNTIME / "sdrplay_apiService"
    library = _RUNTIME / "libsdrplay_api.so.3.15"
    soname = _RUNTIME / "libsdrplay_api.so.3"

    _regular_elf(service, executable=True)
    _regular_elf(library)

    if not soname.is_symlink() or not soname.resolve().is_relative_to(_RUNTIME):
        raise RuntimeError("libsdrplay_api.so.3 must resolve inside the project runtime")

    template = _TEMPLATE.read_text(encoding="utf-8")
    rendered = (
        template
        .replace("@STATION_DIR@", str(_ROOT))
        .replace("@STATION_USER@", options.user)
    )
    if "@STATION_" in rendered:
        raise RuntimeError("unresolved systemd template variable")

    _OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    _OUTPUT.write_text(rendered, encoding="utf-8")

    result = subprocess.run(
        ("systemd-analyze", "verify", str(_OUTPUT)),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    diagnostics = result.stdout + result.stderr
    if result.returncode != 0 or str(_OUTPUT) in diagnostics:
        raise RuntimeError(diagnostics.strip() or "systemd unit validation failed")

    subprocess.run(
        ("git", "check-ignore", "-q", str(_OUTPUT.relative_to(_ROOT))),
        cwd=_ROOT,
        check=True,
    )

    print("SDRPLAY_SERVICE_USER=", options.user)
    print("SDRPLAY_SERVICE_UNIT=", _OUTPUT)
    print("SDRPLAY_PERSISTENT_SERVICE_RENDER: OK")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

import argparse
import asyncio
import json
import platform
import sys
from collections.abc import Sequence
from pathlib import Path
from importlib.metadata import PackageNotFoundError, version

from satnogs_ng_addon_sdk import API_VERSION

from .discovery import discover_addons
from .network import SatnogsNetworkClient
from .runtime import RuntimeState, StationRuntime
from .station_config import StationConfig
from .service import StationService

def _package_version() -> str:
    try:
        return version("satnogs-ng-core")
    except PackageNotFoundError:
        return "0.1.0.dev0"

def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="satnogs-ng", description="YL3GBC SatNOGS-NG runtime")
    parser.add_argument("--version", action="version", version=f"%(prog)s {_package_version()}")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="report runtime identity and compatibility")
    commands.add_parser("addons", help="list discovered add-ons and capabilities")
    network = commands.add_parser("network-check", help="verify read-only SatNOGS Network access")
    network.add_argument("--env-file", type=Path, default=Path("station.env"))
    run = commands.add_parser("run", help="run the SatNOGS-NG station service")
    run.add_argument("--station-id", type=int, default=2729)
    run.add_argument("--data-dir", type=Path, default=Path.home() / ".local" / "state" / "satnogs-ng")
    return parser

def _doctor() -> int:
    python = tuple(map(int, platform.python_version_tuple()))
    compatible = (3, 14, 7) <= python < (3, 16, 0) and API_VERSION == 1
    report = {"addon_api": API_VERSION, "compatible": compatible, "executable": sys.executable, "machine": platform.machine(), "python": platform.python_version(), "version": _package_version()}
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if compatible else 2

def _addons() -> int:
    registry = discover_addons()
    addons = [{"name": item.name, "version": item.version, "api_version": item.api_version, "capabilities": list(item.capabilities)} for item in registry.manifests()]
    print(json.dumps({"addons": addons}, indent=2, sort_keys=True))
    return 0

def _network_check(env_file: Path) -> int:
    config = StationConfig.from_file(env_file, {})
    jobs = SatnogsNetworkClient(config).fetch_jobs()
    print(json.dumps({"job_ids": [job["id"] for job in jobs], "jobs": len(jobs), "station_id": config.station_id}, sort_keys=True))
    return 0

def _run_service(station_id: int, data_dir: Path) -> int:
    runtime = StationRuntime(station_id, data_dir.expanduser().resolve())
    state = asyncio.run(StationService(runtime).run())
    print(json.dumps({"state": state, "station_id": station_id}, sort_keys=True))
    return 0 if state is RuntimeState.STOPPED else 2

def main(argv: Sequence[str] | None = None) -> int:
    options = _parser().parse_args(argv)
    if options.command == "doctor":
        return _doctor()
    if options.command == "addons":
        return _addons()
    if options.command == "network-check":
        return _network_check(options.env_file)
    if options.command == "run":
        return _run_service(options.station_id, options.data_dir)
    raise RuntimeError(f"unsupported command: {options.command}")

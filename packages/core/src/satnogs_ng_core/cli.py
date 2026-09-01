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
from .job_poller import NetworkJobPoller
from .native_gr4 import NativeGr4Service
from .network import SatnogsNetworkClient
from .network_planning import NetworkPlanningService
from .runtime import RuntimeState, StationRuntime
from .station_config import StationConfig
from .service import StationService

_DEFAULT_GR4_EXECUTABLE = Path(__file__).resolve().parents[4] / "toolchains/prefix/satnogs-ng/bin/satnogs-gr4-core"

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
    network.add_argument("--receiver-env-file", type=Path)
    dry = commands.add_parser("run-dry", help="run network planning without observation execution")
    dry.add_argument("--env-file", type=Path, default=Path("station.env"))
    dry.add_argument("--receiver-env-file", type=Path)
    dry.add_argument("--data-dir", type=Path, default=Path.home() / ".local" / "state" / "satnogs-ng")
    dry.add_argument("--gr4-executable", type=Path, default=_DEFAULT_GR4_EXECUTABLE)
    dry.add_argument("--poll-interval", type=float, default=60.0)
    run = commands.add_parser("run", help="run the SatNOGS-NG station service")
    run.add_argument("--env-file", type=Path, default=Path("station.env"))
    run.add_argument("--receiver-env-file", type=Path)
    run.add_argument("--gr4-executable", type=Path, default=_DEFAULT_GR4_EXECUTABLE)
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

def _network_check(env_file: Path, receiver_env_file: Path | None) -> int:
    config = StationConfig.from_files(env_file, receiver_env_file, {})
    jobs = SatnogsNetworkClient(config).fetch_jobs()
    print(json.dumps({"job_ids": [job["id"] for job in jobs], "jobs": len(jobs), "station_id": config.station_id}, sort_keys=True))
    return 0

def _run_dry(env_file: Path, receiver_env_file: Path | None, data_dir: Path, gr4_executable: Path, poll_interval: float) -> int:
    config = StationConfig.from_files(env_file, receiver_env_file, {})
    planning = NetworkPlanningService(NetworkJobPoller(SatnogsNetworkClient(config), poll_interval))
    native = NativeGr4Service(gr4_executable.expanduser().resolve())
    runtime = StationRuntime(config.station_id, data_dir.expanduser().resolve(), native_gr4=native, network_planning=planning)
    state = asyncio.run(StationService(runtime).run())
    report = {"jobs": len(planning.schedule.jobs), "network_planning": planning.state, "state": state, "station_id": config.station_id}
    print(json.dumps(report, sort_keys=True))
    return 0 if state is RuntimeState.STOPPED else 2

def _run_service(env_file: Path, receiver_env_file: Path | None, data_dir: Path, gr4_executable: Path) -> int:
    config = StationConfig.from_files(env_file, receiver_env_file, {})
    native = NativeGr4Service(gr4_executable.expanduser().resolve())
    runtime = StationRuntime(config.station_id, data_dir.expanduser().resolve(), native_gr4=native)
    state = asyncio.run(StationService(runtime).run())
    print(json.dumps({"state": state, "station_id": config.station_id}, sort_keys=True))
    return 0 if state is RuntimeState.STOPPED else 2

def main(argv: Sequence[str] | None = None) -> int:
    options = _parser().parse_args(argv)
    if options.command == "doctor":
        return _doctor()
    if options.command == "addons":
        return _addons()
    if options.command == "network-check":
        return _network_check(options.env_file, options.receiver_env_file)
    if options.command == "run-dry":
        return _run_dry(options.env_file, options.receiver_env_file, options.data_dir, options.gr4_executable, options.poll_interval)
    if options.command == "run":
        return _run_service(options.env_file, options.receiver_env_file, options.data_dir, options.gr4_executable)
    raise RuntimeError(f"unsupported command: {options.command}")

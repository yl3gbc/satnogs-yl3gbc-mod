"""Monitor settings from the client container environment (station.env)."""

import os
from dataclasses import dataclass
from pathlib import Path


def _env(name: str, default: str) -> str:
    return os.environ.get(name, "").strip() or default


@dataclass(frozen=True)
class Settings:
    station_id: int
    network_api: str
    db_path: Path
    sync_interval: int
    retention_days: int


settings = Settings(
    station_id=int(_env("SATNOGS_STATION_ID", "0")),
    network_api=_env("SATNOGS_NETWORK_API_URL", "https://network.satnogs.org/api/"),
    db_path=Path(_env("MONITOR_DB_PATH", "/var/lib/satnogs-client/monitor/monitor.duckdb")),
    sync_interval=int(_env("MONITOR_SYNC_INTERVAL", "300")),
    retention_days=int(_env("MONITOR_RETENTION_DAYS", "90")),
)

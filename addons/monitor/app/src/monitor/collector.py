"""SatNOGS Network API -> DuckDB. No MQTT."""

import json
import logging
import re
import threading
import time
import urllib.request
from datetime import UTC, datetime, timedelta

from monitor import db
from monitor.config import settings

log = logging.getLogger("monitor")

NEXT = re.compile(r'<([^>]+)>;\s*rel="next"')
IMAGE = (".png", ".jpg", ".jpeg")
RECENT_DAYS = 2


def _get(url: str):
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        link = NEXT.search(r.headers.get("Link") or "")
        return json.load(r), (link.group(1) if link else None)


def _ts(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None


def _row(o: dict) -> dict:
    files = [d.get("payload_demod") if isinstance(d, dict) else d
             for d in o.get("demoddata") or []]
    files = [str(f) for f in files if f]
    images = [f for f in files if f.lower().endswith(IMAGE)]
    baud = o.get("transmitter_baud")
    return {
        "observation_id": o["id"],
        "started_at": _ts(o.get("start")),
        "stopped_at": _ts(o.get("end")),
        "norad": o.get("norad_cat_id"),
        "satellite": (o.get("tle0") or "").removeprefix("0 ").strip() or None,
        "mode": o.get("transmitter_mode"),
        "transmitter": o.get("transmitter_description"),
        "frequency_hz": o.get("observation_frequency"),
        "baud": int(baud) if isinstance(baud, int | float) else None,
        "max_altitude": o.get("max_altitude"),
        "rise_azimuth": o.get("rise_azimuth"),
        "set_azimuth": o.get("set_azimuth"),
        "status": o.get("status"),
        "waterfall_status": o.get("waterfall_status"),
        "waterfall": o.get("waterfall"),
        "audio": o.get("payload"),
        "packets": len(files) - len(images),
        "images": images,
        "client_version": o.get("client_version") or None,
    }


def sync() -> None:
    """Newest first; whole retention period on an empty DB, else the last days."""

    days = settings.retention_days if db.count() == 0 else RECENT_DAYS
    cutoff = datetime.now(UTC) - timedelta(days=days)
    url = f"{settings.network_api.rstrip('/')}/observations/?ground_station={settings.station_id}"
    stored = 0
    while url:
        page, url = _get(url)
        for o in page:
            row = _row(o)
            if row["started_at"] and row["started_at"] < cutoff:
                url = None
                break
            db.insert_observation(row)
            stored += 1
        time.sleep(1)
    log.info("network sync: %d observations", stored)


def cleanup() -> None:
    db.delete_older_than(datetime.now(UTC) - timedelta(days=settings.retention_days))


def _loop(name: str, interval: int, func) -> None:
    def run():
        while True:
            try:
                func()
            except Exception:
                log.exception("%s failed", name)
            time.sleep(interval)

    threading.Thread(target=run, name=name, daemon=True).start()


def start() -> None:
    _loop("network", settings.sync_interval, sync)
    _loop("cleanup", 3600, cleanup)


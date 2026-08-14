#!/usr/bin/env python3
"""YL3GBC SatNOGS Monitor.

Read-only SatNOGS station dashboard. The local signal-YYYY-MM-DD.txt daily
log is intentionally NOT read by the monitor. Station and observation data
come from the public SatNOGS Network API; local access is limited to harmless
system/runtime status.
Uses only the Python standard library and never accesses SDR or USB devices.
"""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
import mimetypes
import os
import re
import shutil
import time
from datetime import datetime, timedelta, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen


APP_DIR = Path(__file__).resolve().parent
WEB_DIR = APP_DIR / "web"
STATION_ROOT = Path(
    os.environ.get("SATNOGS_MONITOR_STATION_ROOT", str(APP_DIR.parent))
).resolve()
MANIFEST_PATH = Path(
    os.environ.get(
        "SATNOGS_MONITOR_MANIFEST",
        str(STATION_ROOT / "app" / "satyaml-runtime" / "MANIFEST.tsv"),
    )
).resolve()
IMAGE_DIR = Path(
    os.environ.get("SATNOGS_MONITOR_IMAGE_DIR", "/mnt/satnogs-iq/images")
).resolve()
DEFAULT_STATION_ID = os.environ.get("SATNOGS_MONITOR_STATION_ID", "2729")
SIGNAL_LOG_DIR = Path(os.environ.get(
    "SATNOGS_MONITOR_SIGNAL_LOG_DIR",
    str(STATION_ROOT / "logs"),
)).resolve()
SIGNAL_LOG_ALLOWED = os.environ.get(
    "SATNOGS_MONITOR_SIGNAL_LOG", "0"
).strip().lower() in {"1", "true", "yes", "on"}
LISTEN_HOST = os.environ.get("SATNOGS_MONITOR_HOST", "0.0.0.0")
LISTEN_PORT = int(os.environ.get("SATNOGS_MONITOR_PORT", "8080"))
NETWORK_BASE = "https://network.satnogs.org"
DB_BASE = "https://db.satnogs.org"
USER_AGENT = "YL3GBC-SatNOGS-Monitor/current"
REMOTE_CACHE_SECONDS = 60
DB_CACHE_SECONDS = 86400


NUMBER_RE = re.compile(r"[-+]?[0-9]+(?:\.[0-9]+)?")
STATION_ID_RE = re.compile(r"^[0-9]{1,9}$")
REMOTE_CACHE: dict[str, tuple[float, object]] = {}
REMOTE_CACHE_LOCK = Lock()
LAST_GOOD_OBSERVATIONS: dict[str, list[dict[str, object]]] = {}
LAST_GOOD_LOCK = Lock()
OBSERVATIONS_API_BLOCKED = False


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_number(value: str | None) -> float | None:
    if not value:
        return None
    match = NUMBER_RE.search(value.replace(",", "."))
    if not match:
        return None
    try:
        return float(match.group(0))
    except ValueError:
        return None



def count_manifest_entries() -> int:
    if not MANIFEST_PATH.is_file():
        return 0
    try:
        with MANIFEST_PATH.open("r", encoding="utf-8", errors="replace") as handle:
            return sum(1 for index, line in enumerate(handle) if index > 0 and line.strip())
    except OSError:
        return 0


def count_images() -> int | None:
    if not IMAGE_DIR.is_dir():
        return None
    image_extensions = {".jpg", ".jpeg", ".png", ".webp"}
    count = 0
    try:
        for path in IMAGE_DIR.rglob("*"):
            if path.is_file() and path.suffix.lower() in image_extensions:
                count += 1
    except OSError:
        return None
    return count


def disk_info(path: Path) -> dict[str, object] | None:
    existing = path
    while not existing.exists() and existing != existing.parent:
        existing = existing.parent
    try:
        usage = shutil.disk_usage(existing)
    except OSError:
        return None
    used = usage.total - usage.free
    return {
        "path": str(path),
        "total": usage.total,
        "used": used,
        "free": usage.free,
        "percent": round((used / usage.total) * 100, 1) if usage.total else 0,
    }


def memory_info() -> dict[str, object] | None:
    values: dict[str, int] = {}
    try:
        with Path("/proc/meminfo").open("r", encoding="ascii") as handle:
            for line in handle:
                key, raw_value = line.split(":", 1)
                match = NUMBER_RE.search(raw_value)
                if match:
                    values[key] = int(match.group(0)) * 1024
    except (OSError, ValueError):
        return None

    total = values.get("MemTotal")
    available = values.get("MemAvailable")
    if total is None or available is None:
        return None
    used = total - available
    return {
        "total": total,
        "used": used,
        "available": available,
        "percent": round((used / total) * 100, 1) if total else 0,
    }


def system_info() -> dict[str, object]:
    load = None
    uptime = None
    try:
        load = Path("/proc/loadavg").read_text(encoding="ascii").split()[:3]
    except OSError:
        pass
    try:
        uptime = int(float(Path("/proc/uptime").read_text(encoding="ascii").split()[0]))
    except (OSError, ValueError, IndexError):
        pass
    return {
        "load": load,
        "uptime_seconds": uptime,
        "memory": memory_info(),
        "station_disk": disk_info(STATION_ROOT),
        "image_disk": disk_info(IMAGE_DIR) if IMAGE_DIR.exists() else None,
    }


def read_signal_log_rows(limit=200):
    if not SIGNAL_LOG_ALLOWED or not SIGNAL_LOG_DIR.is_dir():
        return []
    rows=[]
    for path in sorted(SIGNAL_LOG_DIR.glob("signal-*.txt")):
        try:
            lines=path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            parts=[x.strip() for x in line.split(" | ")]
            if len(parts) < 2:
                continue
            fields={"time": parts[0]}
            for item in parts[1:]:
                item=item.replace("≈","=",1)
                if "=" in item:
                    key,value=item.split("=",1)
                    fields[key.strip()]=value.strip()
            rows.append(fields)
    return rows[-limit:]


def local_payload() -> dict[str, object]:
    """Return local system/runtime status only.

    Deliberately does not inspect station_root/logs/signal-*.txt. The historic
    daily signal logger may continue to exist as an independent add-on, but
    the monitor has no dependency on it.
    """
    return {
        "generated_at": utc_now(),
        "default_station_id": DEFAULT_STATION_ID,
        "local_signal_log_enabled": SIGNAL_LOG_ALLOWED,
        "local_signal_log_available": SIGNAL_LOG_DIR.is_dir(),
        "paths": {
            "station_root": str(STATION_ROOT),
            "manifest_available": MANIFEST_PATH.is_file(),
            "images_available": IMAGE_DIR.is_dir(),
        },
        "satyaml_count": count_manifest_entries(),
        "image_count": count_images(),
        "system": system_info(),
    }


def cached_json(url: str, ttl=REMOTE_CACHE_SECONDS) -> object:
    now = time.monotonic()
    with REMOTE_CACHE_LOCK:
        cached = REMOTE_CACHE.get(url)
        if cached and now - cached[0] < ttl:
            return cached[1]

    request = Request(url, headers={"Accept": "application/json", "User-Agent": USER_AGENT})
    with urlopen(request, timeout=12) as response:
        payload = json.loads(response.read().decode("utf-8"))

    with REMOTE_CACHE_LOCK:
        REMOTE_CACHE[url] = (now, payload)
    return payload


def normalize_collection(payload: object) -> list[dict[str, object]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        results = payload.get("results")
        if isinstance(results, list):
            return [item for item in results if isinstance(item, dict)]
        return [payload]
    return []



def fetch_satnogs_db_name(norad: str) -> str | None:
    norad = str(norad or "").strip()
    if not norad.isdigit():
        return None

    url = (
        f"{DB_BASE}/api/satellites/?"
        f"{urlencode({'norad_cat_id': norad})}"
    )

    try:
        rows = normalize_collection(cached_json(url, DB_CACHE_SECONDS))
    except (
        HTTPError,
        URLError,
        TimeoutError,
        OSError,
        json.JSONDecodeError,
    ):
        return None

    for row in rows:
        if str(row.get("norad_cat_id", "")).strip() != norad:
            continue

        name = row.get("name")
        if name:
            return str(name).strip()

    return None


def fetch_satnogs_db_image(norad: str) -> str | None:
    norad = str(norad or "").strip()
    if not norad.isdigit():
        return None
    url = f"{DB_BASE}/api/satellites/?{urlencode({'norad_cat_id': norad})}"
    try:
        rows = normalize_collection(cached_json(url, DB_CACHE_SECONDS))
    except (HTTPError, URLError, TimeoutError, OSError, json.JSONDecodeError):
        return None
    for row in rows:
        if str(row.get("norad_cat_id", "")).strip() != norad:
            continue
        image = str(row.get("image") or "").strip()
        if not image:
            return None
        if image.startswith(("http://", "https://")):
            return image
        return (
            "https://db-satnogs.freetls.fastly.net/media/"
            + image.lstrip("/")
        )
    return None


def enrich_observation_names(
    observations: list[dict[str, object]],
) -> list[dict[str, object]]:
    norads = sorted({
        str(row.get("norad_cat_id", row.get("norad", ""))).strip()
        for row in observations
        if str(row.get("norad_cat_id", row.get("norad", ""))).strip().isdigit()
    })

    if not norads:
        return observations

    workers = min(8, len(norads))

    with ThreadPoolExecutor(max_workers=workers) as executor:
        resolved = dict(
            zip(norads, executor.map(fetch_satnogs_db_name, norads))
        )

    result = []

    for row in observations:
        item = dict(row)

        norad = str(
            item.get("norad_cat_id", item.get("norad", ""))
        ).strip()

        db_name = resolved.get(norad)

        if db_name:
            item["satnogs_db_name"] = db_name

        db_image = fetch_satnogs_db_image(norad)
        if db_image:
            item["satnogs_db_image"] = db_image

        result.append(item)

    return result


def fetch_db_transmitter(uuid: str):
    uuid = str(uuid or "").strip()
    if not uuid:
        return None
    url = f"{DB_BASE}/api/transmitters/{uuid}/"
    try:
        row = cached_json(url, DB_CACHE_SECONDS)
    except (HTTPError, URLError, TimeoutError, OSError,
            json.JSONDecodeError):
        return None
    return row if isinstance(row, dict) else None


def enrich_transmitters(rows):
    uuids = sorted({
        str(x.get("transmitter") or "").strip()
        for x in rows if x.get("transmitter")
    })
    if not uuids:
        return rows
    workers = min(8, len(uuids))
    with ThreadPoolExecutor(max_workers=workers) as ex:
        found = dict(zip(uuids, ex.map(fetch_db_transmitter, uuids)))
    result = []
    for row in rows:
        item = dict(row)
        tx = found.get(str(item.get("transmitter") or "").strip())
        if tx:
            freq = tx.get("downlink_low")
            if item.get("frequency") in (None, "", 0):
                item["frequency"] = freq
            if item.get("downlink_low") in (None, "", 0):
                item["downlink_low"] = freq
            if not item.get("transmitter_mode"):
                item["transmitter_mode"] = tx.get("mode")
        result.append(item)
    return result


def fetch_today_observations(station_id: str):
    global OBSERVATIONS_API_BLOCKED

    if OBSERVATIONS_API_BLOCKED:
        return []

    today = datetime.now(timezone.utc).date()
    tomorrow = today.fromordinal(today.toordinal() + 1)
    params = {
        "ground_station": station_id,
        "start__gte": today.isoformat() + "T00:00:00Z",
        "start__lt": tomorrow.isoformat() + "T00:00:00Z",
    }
    url = NETWORK_BASE + "/api/observations/?" + urlencode(params)

    try:
        payload = cached_json(url, 300)
    except HTTPError as error:
        if error.code == 429:
            OBSERVATIONS_API_BLOCKED = True
            print("Observations API BLOĶĒTS pēc HTTP 429", flush=True)
            return []
        raise

    rows = normalize_collection(payload)
    rows.sort(key=lambda x: str(x.get("start", "")), reverse=True)
    return rows

def orbit_look(tle1, tle2, lat, lon, alt=0):
    import math, sys
    src=str(APP_DIR / "orbit-src" / "python-sgp4")
    if src not in sys.path:
        sys.path.insert(0, src)
    from sgp4.api import Satrec, jday
    now=datetime.now(timezone.utc)
    sat=Satrec.twoline2rv(str(tle1), str(tle2))
    jd,fr=jday(now.year,now.month,now.day,now.hour,now.minute,
               now.second+now.microsecond/1e6)
    err,r,_=sat.sgp4(jd,fr)
    if err:
        raise ValueError(f"SGP4 error {err}")
    T=(jd+fr-2451545.0)/36525.0
    g=(67310.54841+(876600*3600+8640184.812866)*T+
       .093104*T*T-6.2e-6*T*T*T)*math.pi/43200
    c,ss=math.cos(g),math.sin(g)
    x,y,z=c*r[0]+ss*r[1],-ss*r[0]+c*r[1],r[2]
    la,lo=math.radians(float(lat)),math.radians(float(lon))
    a,f=6378.137,1/298.257223563; e2=f*(2-f)
    N=a/math.sqrt(1-e2*math.sin(la)**2)
    sx=(N+float(alt)/1000)*math.cos(la)*math.cos(lo)
    sy=(N+float(alt)/1000)*math.cos(la)*math.sin(lo)
    sz=(N*(1-e2)+float(alt)/1000)*math.sin(la)
    dx,dy,dz=x-sx,y-sy,z-sz
    E=-math.sin(lo)*dx+math.cos(lo)*dy
    No=-math.sin(la)*math.cos(lo)*dx-math.sin(la)*math.sin(lo)*dy+math.cos(la)*dz
    U=math.cos(la)*math.cos(lo)*dx+math.cos(la)*math.sin(lo)*dy+math.sin(la)*dz
    return {"time":utc_now(),"azimuth":round(math.degrees(math.atan2(E,No))%360,2),
            "elevation":round(math.degrees(math.atan2(U,math.hypot(E,No))),2)}


def station_timezone(station):
    import math
    if not station:
        return None
    try:
        lat=float(station.get("lat"))
        lon=float(station.get("lng"))
    except (TypeError, ValueError):
        return None
    tab=Path("/usr/share/zoneinfo/zone1970.tab")
    if not tab.is_file():
        return None
    def one(v,n):
        sign=-1 if v[0]=="-" else 1; x=v[1:]
        d=int(x[:n]); m=int(x[n:n+2])
        sec=int(x[n+2:]) if len(x)>n+2 else 0
        return sign*(d+m/60+sec/3600)
    def pair(v):
        i=next(i for i,c in enumerate(v[1:],1) if c in "+-")
        return one(v[:i],2),one(v[i:],3)
    best=None; dist=float("inf")
    for line in tab.read_text().splitlines():
        if not line or line.startswith("#"): continue
        q=line.split("\t"); a,b=pair(q[1])
        d=(a-lat)**2+((b-lon)*math.cos(math.radians(lat)))**2
        if d<dist: dist=d; best=q[2]
    return best


def fetch_station(station_id: str) -> dict[str, object]:
    if not STATION_ID_RE.fullmatch(station_id):
        raise ValueError("Stacijas ID jābūt skaitlim")

    station_payload: object | None = None
    station_error: str | None = None
    station_urls = [
        f"{NETWORK_BASE}/api/stations/{station_id}/",
        f"{NETWORK_BASE}/api/stations/?{urlencode({'id': station_id})}",
    ]
    for url in station_urls:
        try:
            station_payload = cached_json(url)
            if normalize_collection(station_payload):
                break
        except (
            HTTPError,
            URLError,
            TimeoutError,
            OSError,
            json.JSONDecodeError,
        ) as error:
            station_error = str(error)

    station_rows = normalize_collection(station_payload)
    station = next(
        (
            row
            for row in station_rows
            if str(row.get("id", row.get("station_id", ""))) == station_id
        ),
        station_rows[0] if station_rows else None,
    )

    first_observation = None
    observations_total = (
        station.get("observations")
        if station else None
    )

    today_observations = []
    observations_error: str | None = None

    try:
        today_observations = fetch_today_observations(station_id)
    except (HTTPError, URLError, TimeoutError, OSError,
            json.JSONDecodeError) as error:
        observations_error = str(error)
        print(f"TODAY observations error: {error}", flush=True)

    with LAST_GOOD_LOCK:
        if today_observations:
            LAST_GOOD_OBSERVATIONS[station_id] = [
                dict(row) for row in today_observations
            ]
        elif station_id in LAST_GOOD_OBSERVATIONS:
            today_observations = [
                dict(row)
                for row in LAST_GOOD_OBSERVATIONS[station_id]
            ]

    today_observations = enrich_observation_names(today_observations)
    today_observations = enrich_transmitters(today_observations)

    observations = today_observations
    future_observations = []

    jobs = []
    jobs_url = (
        f"{NETWORK_BASE}/api/jobs/?"
        f"{urlencode({'ground_station': station_id})}"
    )
    try:
        jobs = normalize_collection(cached_json(jobs_url))
        now_ts = datetime.now(timezone.utc).timestamp()

        def job_time(row, key, default):
            try:
                value = str(row.get(key, "")).replace("Z", "+00:00")
                return datetime.fromisoformat(value).timestamp()
            except ValueError:
                return default

        jobs = [row for row in jobs if job_time(row, "end", 0) >= now_ts]
        jobs.sort(key=lambda row: job_time(row, "start", float("inf")))
        jobs = enrich_observation_names(jobs[:100])
    except (HTTPError, URLError, TimeoutError, OSError, json.JSONDecodeError):
        jobs = []

    if station is None and not observations:
        raise RuntimeError(station_error or observations_error or "Stacija nav atrasta")

    return {
        "generated_at": utc_now(),
        "station_id": station_id,
        "station": station,
        "station_timezone": station_timezone(station),
        "first_observation": first_observation,
        "observations_total": observations_total,
        "observations": observations,
        "today_observations": today_observations,
        "jobs": jobs,
        "future_observations": future_observations,
        "public_url": f"{NETWORK_BASE}/stations/{station_id}/",
        "partial_error": station_error if station is None else observations_error,
    }


class MonitorHandler(BaseHTTPRequestHandler):
    server_version = "YL3GBCMonitor"

    def log_message(self, fmt: str, *args: object) -> None:
        print(f"{self.log_date_time_string()} {self.address_string()} {fmt % args}", flush=True)

    def send_json(self, payload: object, status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def send_static(self, relative: str) -> None:
        requested = (WEB_DIR / relative).resolve()
        try:
            requested.relative_to(WEB_DIR.resolve())
        except ValueError:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        if not requested.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        content_type = mimetypes.guess_type(requested.name)[0] or "application/octet-stream"
        body = requested.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/api/local":
            self.send_json(local_payload())
            return
        if parsed.path == "/api/signal-log":
            self.send_json({
                "enabled": SIGNAL_LOG_ALLOWED,
                "available": SIGNAL_LOG_DIR.is_dir(),
                "rows": read_signal_log_rows(200),
            })
            return
        if parsed.path == "/api/station":
            station_id = parse_qs(parsed.query).get("id", [""])[0].strip()
            try:
                self.send_json(fetch_station(station_id))
            except ValueError as error:
                self.send_json({"error": str(error)}, HTTPStatus.BAD_REQUEST)
            except RuntimeError as error:
                self.send_json({"error": str(error)}, HTTPStatus.BAD_GATEWAY)
            return
        if parsed.path == "/api/orbit":
            q = parse_qs(parsed.query)
            try:
                result = orbit_look(
                    q.get("tle1", [""])[0],
                    q.get("tle2", [""])[0],
                    float(q.get("lat", [""])[0]),
                    float(q.get("lon", [""])[0]),
                    float(q.get("alt", ["0"])[0]),
                )
                self.send_json(result)
            except (ValueError, TypeError) as error:
                self.send_json(
                    {"error": str(error)},
                    HTTPStatus.BAD_REQUEST
                )
            return
        if parsed.path == "/api/health":
            self.send_json({"status": "ok", "time": utc_now()})
            return
        if parsed.path == "/":
            self.send_static("index.html")
            return
        if parsed.path.startswith("/static/"):
            self.send_static(parsed.path.removeprefix("/static/"))
            return
        self.send_error(HTTPStatus.NOT_FOUND)


def main() -> None:
    server = ThreadingHTTPServer((LISTEN_HOST, LISTEN_PORT), MonitorHandler)
    print(
        f"YL3GBC SatNOGS Monitor: http://{LISTEN_HOST}:{LISTEN_PORT} "
        f"(station {DEFAULT_STATION_ID})",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

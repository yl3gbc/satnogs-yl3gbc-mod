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
import hashlib
import hmac
from concurrent.futures import ThreadPoolExecutor
import mimetypes
import os
import subprocess
import re
import shutil
import secrets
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
SIGNAL_LOG_STATE_FILE = STATION_ROOT / ".monitor-signal-log"
_env_signal_log = os.environ.get(
    "SATNOGS_MONITOR_SIGNAL_LOG", "0"
).strip().lower() in {"1", "true", "yes", "on"}
try:
    SIGNAL_LOG_ALLOWED = SIGNAL_LOG_STATE_FILE.read_text(
        encoding="utf-8").strip() == "1"
except OSError:
    SIGNAL_LOG_ALLOWED = _env_signal_log
MONITOR_ENV_FILE = Path(os.environ.get(
    "SATNOGS_MONITOR_ENV_FILE",
    str(STATION_ROOT / "station.env"),
)).resolve()

WRITE_AUTH_FILE = STATION_ROOT / ".monitor-write-auth"
ALFA_PREVIEW_ONLY = True

def verify_admin_password(password):
    try:
        raw=WRITE_AUTH_FILE.read_text(encoding="ascii").strip()
        salt_hex,digest_hex=raw.split(":",1)
        digest=hashlib.pbkdf2_hmac(
            "sha256",str(password).encode("utf-8"),
            bytes.fromhex(salt_hex),600000)
        return hmac.compare_digest(digest.hex(),digest_hex)
    except (OSError,ValueError):
        return False

def satnogs_api_token():
    token=os.environ.get("SATNOGS_API_TOKEN", "").strip()
    if token:
        return token
    try:
        for line in MONITOR_ENV_FILE.read_text(encoding="utf-8").splitlines():
            line=line.strip()
            if line.startswith("SATNOGS_API_TOKEN="):
                return line.split("=",1)[1].strip().strip("'\\\"")
    except OSError:
        pass
    return ""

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
ADMIN_SESSIONS = {}
ADMIN_SESSIONS_LOCK = Lock()
ADMIN_SESSION_SECONDS = 8 * 60 * 60
ADMIN_LOGIN_MAX_ATTEMPTS = 3
ADMIN_LOGIN_LOCK_SECONDS = 15 * 60
ADMIN_LOGIN_FAILURES = {}
ADMIN_LOGIN_LOCK = Lock()

def admin_login_check(ip):
    now=time.time()
    with ADMIN_LOGIN_LOCK:
        row=ADMIN_LOGIN_FAILURES.get(ip,{"count":0,"locked_until":0})
        if row["locked_until"]>now:
            return False,int(row["locked_until"]-now),0
        if row["locked_until"]:
            row={"count":0,"locked_until":0}
            ADMIN_LOGIN_FAILURES[ip]=row
        return True,0,ADMIN_LOGIN_MAX_ATTEMPTS-row["count"]

def admin_login_failed(ip):
    now=time.time()
    with ADMIN_LOGIN_LOCK:
        row=ADMIN_LOGIN_FAILURES.get(ip,{"count":0,"locked_until":0})
        row["count"]+=1
        if row["count"]>=ADMIN_LOGIN_MAX_ATTEMPTS:
            row={"count":3,"locked_until":now+ADMIN_LOGIN_LOCK_SECONDS}
        ADMIN_LOGIN_FAILURES[ip]=row
        return row

def admin_login_success(ip):
    with ADMIN_LOGIN_LOCK:
        ADMIN_LOGIN_FAILURES.pop(ip,None)


def create_admin_session():
    token=secrets.token_urlsafe(32)
    expires=time.time()+ADMIN_SESSION_SECONDS
    with ADMIN_SESSIONS_LOCK:
        ADMIN_SESSIONS[token]=expires
    return token

def admin_session_valid(token):
    if not token:
        return False
    now=time.time()
    with ADMIN_SESSIONS_LOCK:
        expires=ADMIN_SESSIONS.get(token)
        if not expires or expires <= now:
            ADMIN_SESSIONS.pop(token,None)
            return False
    return True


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

def waterfall_live_status(obs_id: str):
    obs_id=str(obs_id or "").strip()
    if not obs_id.isdigit():
        raise ValueError("Invalid observation ID")
    cmd=[
        "docker","exec","station2729_satnogs_client_1","sh","-c",
        f'find /tmp/.satnogs/data -type f '
        f'-name "receiving_waterfall_{obs_id}_*" '
        f'-printf "%s %f\\n" 2>/dev/null | tail -1'
    ]
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=4)
    line=r.stdout.strip()
    if not line:
        return {"obs_id":obs_id,"live":False}
    size,name=line.split(" ",1)
    return {
        "obs_id":obs_id,
        "live":True,
        "size":int(size),
        "file":name,
    }


def waterfall_live_data(obs_id, rows=120, bins=256):
    obs_id=str(obs_id or "").strip()
    if not obs_id.isdigit():
        raise ValueError("Invalid observation ID")
    rows=max(10,min(int(rows),240))
    bins=max(64,min(int(bins),512))
    code=r"""
import glob,json,os,sys,numpy as np
obs,limit,bins=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
fs=glob.glob(f"/tmp/.satnogs/data/receiving_waterfall_{obs}_*")
if not fs: print(json.dumps({"obs_id":obs,"live":False})); raise SystemExit
p=max(fs,key=os.path.getmtime)
with open(p,"rb") as f:
 t=np.fromfile(f,"|S32",1)[0].decode().rstrip("\x00"); n=int(np.fromfile(f,">i4",1)[0]); rate=int(np.fromfile(f,">i4",1)[0]); nf=int(np.fromfile(f,">i4",1)[0]); cf=float(np.fromfile(f,">f4",1)[0]); e=int(np.fromfile(f,"<i4",1)[0]); pre="<" if e else ">"
 dt=np.dtype([("tabs",pre+"i8"),("spec",pre+"f4",(n,))]); a=np.fromfile(f,dt)[-limit:]
spec=a["spec"] if a.size else np.empty((0,n)); tabs=a["tabs"].tolist() if a.size else []
if spec.size and bins<n:
 u=(n//bins)*bins; spec=spec[:,:u].reshape(len(spec),bins,-1).mean(2)
print(json.dumps({"obs_id":obs,"live":True,"file":os.path.basename(p),"timestamp":t,"nchan":n,"sample_rate":rate,"nfft_per_row":nf,"center_freq":cf,"tabs":tabs,"power":spec.round(1).tolist()},separators=(",",":")))
"""
    r=subprocess.run(["docker","exec","station2729_satnogs_client_1",
        "python3","-c",code,obs_id,str(rows),str(bins)],
        capture_output=True,text=True,timeout=6)
    if r.returncode:
        raise RuntimeError(r.stderr.strip() or "Waterfall read failed")
    data=json.loads(r.stdout or "{}")
    if data.get("live"):
        data["mode"]="LIVE"
        return data
    try:
        from urllib.request import Request, urlopen
        url=f"https://network.satnogs.org/api/observations/{obs_id}/"
        req=Request(url,headers={"User-Agent":"YL3GBC-SatNOGS-Monitor"})
        with urlopen(req,timeout=6) as response:
            obs=json.load(response)
        final_url=obs.get("waterfall")
        if final_url:
            return {"obs_id":obs_id,"live":False,"final":True,
                    "mode":"FINAL","waterfall":final_url}
    except Exception as exc:
        return {"obs_id":obs_id,"live":False,"final":False,
                "mode":"WAITING","error":str(exc)}
    return {"obs_id":obs_id,"live":False,"final":False,
            "mode":"WAITING"}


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

def orbit_pass(tle1,tle2,lat,lon,alt,start_ms,end_ms,step=10):
    import math,sys
    src=str(APP_DIR/"orbit-src"/"python-sgp4")
    if src not in sys.path: sys.path.insert(0,src)
    from sgp4.api import Satrec,jday
    start=float(start_ms); end=float(end_ms); step=max(5,min(60,int(step)))
    if end<=start or end-start>7200000: raise ValueError("Invalid pass interval")
    sat=Satrec.twoline2rv(str(tle1),str(tle2))
    la,lo=math.radians(float(lat)),math.radians(float(lon))
    a,f=6378.137,1/298.257223563; e2=f*(2-f); b=a*(1-f)
    N=a/math.sqrt(1-e2*math.sin(la)**2); h=float(alt)/1000
    sx=(N+h)*math.cos(la)*math.cos(lo); sy=(N+h)*math.cos(la)*math.sin(lo); sz=(N*(1-e2)+h)*math.sin(la)
    def one(ms):
        dt=datetime.fromtimestamp(ms/1000,timezone.utc); jd,fr=jday(dt.year,dt.month,dt.day,dt.hour,dt.minute,dt.second+dt.microsecond/1e6)
        err,r,_=sat.sgp4(jd,fr)
        if err: raise ValueError(f"SGP4 error {err}")
        T=(jd+fr-2451545.0)/36525; g=(67310.54841+(876600*3600+8640184.812866)*T+.093104*T*T-6.2e-6*T*T*T)*math.pi/43200
        c,ss=math.cos(g),math.sin(g); x,y,z=c*r[0]+ss*r[1],-ss*r[0]+c*r[1],r[2]
        dx,dy,dz=x-sx,y-sy,z-sz; E=-math.sin(lo)*dx+math.cos(lo)*dy; No=-math.sin(la)*math.cos(lo)*dx-math.sin(la)*math.sin(lo)*dy+math.cos(la)*dz; U=math.cos(la)*math.cos(lo)*dx+math.cos(la)*math.sin(lo)*dy+math.sin(la)*dz
        q=math.hypot(x,y); ep2=(a*a-b*b)/(b*b); th=math.atan2(a*z,b*q); slat=math.atan2(z+ep2*b*math.sin(th)**3,q-e2*a*math.cos(th)**3)
        return {"epoch_ms":round(ms),"time":dt.isoformat().replace("+00:00","Z"),"azimuth":round(math.degrees(math.atan2(E,No))%360,2),"elevation":round(math.degrees(math.atan2(U,math.hypot(E,No))),2),"lat":round(math.degrees(slat),5),"lon":round(math.degrees(math.atan2(y,x)),5),
                "altitude_km":round(math.sqrt(x*x+y*y+z*z)-6371.0,2)}
    pts=[one(ms) for ms in range(int(start),int(end)+1,step*1000)]
    if pts[-1]["epoch_ms"]<end-1: pts.append(one(end))
    return {"start_ms":start,"end_ms":end,"step_seconds":step,"max":max(pts,key=lambda x:x["elevation"]),"points":pts}


def next_orbit_pass(tle1,tle2,lat,lon,alt,hours=24,horizon=0,start_ms=None):
    horizon=max(-5.0,min(90.0,float(horizon)))
    now=(int(float(start_ms)) if start_ms is not None
         else int(time.time()*1000)+1000)
    limit=now+max(1,min(48,int(hours)))*3600000
    prev=None; ready=None; aos=None
    cursor=now
    def refine(pair,rising):
        pts=orbit_pass(tle1,tle2,lat,lon,alt,pair[0],pair[1],5)["points"]
        for a,b in zip(pts,pts[1:]):
            if rising and a["elevation"]<horizon<=b["elevation"]:
                return b["epoch_ms"]
            if not rising and a["elevation"]>=horizon>b["elevation"]:
                return b["epoch_ms"]
        return pair[1]
    while cursor<limit:
        stop=min(cursor+7200000,limit)
        pts=orbit_pass(tle1,tle2,lat,lon,alt,cursor,stop,60)["points"]
        for q in pts:
            if prev and q["epoch_ms"]<=prev["epoch_ms"]: continue
            if ready is None: ready=q["elevation"]<horizon
            elif not ready and q["elevation"]<horizon: ready=True
            elif ready and aos is None and prev and prev["elevation"]<horizon<=q["elevation"]:
                aos=(prev["epoch_ms"],q["epoch_ms"])
            elif aos and prev and prev["elevation"]>=horizon>q["elevation"]:
                a=refine(aos,True); b=refine((prev["epoch_ms"],q["epoch_ms"]),False)
                full=orbit_pass(tle1,tle2,lat,lon,alt,a,b,10)
                return {"aos":full["points"][0]["time"],
                        "los":full["points"][-1]["time"],
                        "max":full["max"]}
            prev=q
        cursor=stop
    raise ValueError("Nākamais pārlidojums nav atrasts")

def fetch_current_tle(norad):
    norad=str(norad).strip()
    if not norad.isdigit():
        raise ValueError("Nepareizs NORAD")
    url="https://db.satnogs.org/api/tle/?"+urlencode(
        {"norad_cat_id":norad})
    req=Request(url,headers={
        "Accept":"application/json",
        "User-Agent":USER_AGENT,
    })
    with urlopen(req,timeout=15) as response:
        rows=json.loads(response.read())
    if not rows:
        raise ValueError("TLE nav atrasts")
    row=max(rows,key=lambda x:str(x.get("updated","")))
    if not row.get("tle1") or not row.get("tle2"):
        raise ValueError("TLE dati nepilnīgi")
    return {
        "norad_cat_id":int(norad),
        "tle1":row["tle1"],
        "tle2":row["tle2"],
        "updated":row.get("updated"),
        "source":row.get("tle_source"),
    }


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


def validate_schedule_payload(data):
    station=int(data.get("ground_station",0))
    if str(station) != str(DEFAULT_STATION_ID):
        raise ValueError("Nepareiza ground station")
    tx=str(data.get("transmitter_uuid","")).strip()
    if not tx:
        raise ValueError("Transmitter nav norādīts")
    start=str(data.get("start","")).strip()
    end=str(data.get("end","")).strip()
    def dt(value):
        x=value.replace(" ","T").replace("Z","+00:00")
        d=datetime.fromisoformat(x)
        if d.tzinfo is None:
            d=d.replace(tzinfo=timezone.utc)
        return d.astimezone(timezone.utc)
    a,b=dt(start),dt(end)
    if a <= datetime.now(timezone.utc):
        raise ValueError("START jābūt nākotnē")
    if b <= a:
        raise ValueError("END jābūt pēc START")
    freq=int(data.get("center_frequency",0))
    if freq <= 0:
        raise ValueError("Nepareiza frekvence")
    return {"start":start,"end":end,"ground_station":station,
            "transmitter_uuid":tx,"center_frequency":freq}

def schedule_satnogs_observation(payload):
    token=satnogs_api_token()
    if not token:
        raise RuntimeError("SATNOGS API token nav pieejams")

    body=json.dumps([payload]).encode("utf-8")
    req=Request(
        NETWORK_BASE + "/api/observations/",
        data=body,
        method="POST",
        headers={
            "Authorization": f"Token {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        },
    )
    with urlopen(req, timeout=15) as response:
        raw=response.read()
        return json.loads(raw) if raw else {}


class MonitorHandler(BaseHTTPRequestHandler):
    server_version = "YL3GBCMonitor"

    def log_message(self, fmt: str, *args: object) -> None:
        print(f"{self.log_date_time_string()} {self.address_string()} {fmt % args}", flush=True)

    def send_json(self, payload: object, status: int = HTTPStatus.OK,
                  headers: dict[str, str] | None = None) -> None:
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for name,value in (headers or {}).items():
            self.send_header(name,value)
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

    def do_POST(self) -> None:  # noqa: N802
        global SIGNAL_LOG_ALLOWED
        parsed = urlparse(self.path)
        if parsed.path == "/api/admin/login":
            ip=self.client_address[0]
            allowed,retry,_=admin_login_check(ip)
            if not allowed:
                self.send_json(
                    {"error":"ADMIN LOCKED","retry_after":retry},
                    HTTPStatus.TOO_MANY_REQUESTS,
                    headers={"Retry-After":str(retry)})
                return
            n=int(self.headers.get("Content-Length","0"))
            try:
                data=json.loads(self.rfile.read(n) or b"{}")
            except json.JSONDecodeError:
                self.send_json({"error":"INVALID JSON"},HTTPStatus.BAD_REQUEST); return
            if not verify_admin_password(data.get("password","")):
                row=admin_login_failed(ip)
                if row["locked_until"]>time.time():
                    self.send_json(
                        {"error":"ADMIN LOCKED","retry_after":ADMIN_LOGIN_LOCK_SECONDS},
                        HTTPStatus.TOO_MANY_REQUESTS); return
                self.send_json(
                    {"error":"LOGIN FAILED",
                     "attempts_left":ADMIN_LOGIN_MAX_ATTEMPTS-row["count"]},
                    HTTPStatus.UNAUTHORIZED); return
            admin_login_success(ip)
            token=create_admin_session()
            secure="; Secure" if os.environ.get("SATNOGS_MONITOR_COOKIE_SECURE","0")=="1" else ""
            cookie=f"yl3gbc_admin={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age={ADMIN_SESSION_SECONDS}{secure}"
            self.send_json({"ok":True,"expires_in":ADMIN_SESSION_SECONDS},
                           headers={"Set-Cookie":cookie})
            return
        if parsed.path == "/api/admin/logout":
            cookies={}
            for part in self.headers.get("Cookie","").split(";"):
                if "=" in part:
                    k,v=part.strip().split("=",1)
                    cookies[k]=v
            token=cookies.get("yl3gbc_admin","")
            if token:
                with ADMIN_SESSIONS_LOCK:
                    ADMIN_SESSIONS.pop(token,None)
            self.send_json(
                {"ok":True},
                headers={"Set-Cookie":
                    "yl3gbc_admin=; Path=/; HttpOnly; "
                    "SameSite=Strict; Max-Age=0"})
            return
        if parsed.path == "/api/observation/schedule":
            if ALFA_PREVIEW_ONLY:
                self.send_json(
                    {"error":"ALFA PREVIEW ONLY"},
                    HTTPStatus.FORBIDDEN
                )
                return
            cookies={}
            for part in self.headers.get("Cookie","").split(";"):
                if "=" in part:
                    k,v=part.strip().split("=",1)
                    cookies[k]=v
            if not admin_session_valid(cookies.get("yl3gbc_admin","")):
                self.send_json(
                    {"error":"ADMIN LOGIN REQUIRED"},
                    HTTPStatus.UNAUTHORIZED)
                return
            if os.environ.get("SATNOGS_MONITOR_WRITE_ENABLED","0") != "1":
                self.send_json(
                    {"error":"SATNOGS WRITE DISABLED"},
                    HTTPStatus.FORBIDDEN)
                return
            try:
                n=int(self.headers.get("Content-Length","0"))
                data=json.loads(self.rfile.read(n) or b"{}")
                if not isinstance(data,dict):
                    raise ValueError("Payload must be an object")
                data=validate_schedule_payload(data)
                result=schedule_satnogs_observation(data)
                self.send_json({"ok":True,"result":result},HTTPStatus.CREATED)
            except HTTPError as error:
                self.send_json(
                    {"error":f"SatNOGS HTTP {error.code}"},
                    HTTPStatus.BAD_GATEWAY)
            except (ValueError,URLError,TimeoutError,json.JSONDecodeError) as error:
                self.send_json({"error":str(error)},HTTPStatus.BAD_REQUEST)
            return
        if parsed.path != "/api/signal-log":
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        cookies={}
        for part in self.headers.get("Cookie","").split(";"):
            if "=" in part:
                k,v=part.strip().split("=",1)
                cookies[k]=v
        if not admin_session_valid(
            cookies.get("yl3gbc_admin","")
        ):
            self.send_json(
                {"error":"ADMIN LOGIN REQUIRED"},
                HTTPStatus.UNAUTHORIZED
            )
            return

        try:
            n = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(n) or b"{}")
            enabled = bool(data.get("enabled"))
            SIGNAL_LOG_ALLOWED = enabled
            SIGNAL_LOG_STATE_FILE.write_text(
                "1" if enabled else "0", encoding="utf-8")
            self.send_json({"enabled": enabled})
        except (ValueError, OSError, json.JSONDecodeError) as error:
            self.send_json({"error": str(error)}, HTTPStatus.BAD_REQUEST)
        return

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/api/admin/status":
            cookies={}
            for part in self.headers.get("Cookie","").split(";"):
                if "=" in part:
                    k,v=part.strip().split("=",1)
                    cookies[k]=v
            allowed,retry,remaining=admin_login_check(
                self.client_address[0])
            self.send_json({
                "authenticated": admin_session_valid(
                    cookies.get("yl3gbc_admin","")),
                "write_enabled":
                    os.environ.get(
                        "SATNOGS_MONITOR_WRITE_ENABLED","0"
                    ) == "1",
                "login_locked": not allowed,
                "retry_after": retry,
                "attempts_left": remaining,
            })
            return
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
        if parsed.path == "/api/waterfall-live-data":
            q=parse_qs(parsed.query)
            try:
                self.send_json(waterfall_live_data(
                    q.get("obs",[""])[0],
                    q.get("rows",["120"])[0],
                    q.get("bins",["256"])[0],
                ))
            except ValueError as error:
                self.send_json(
                    {"error":str(error)},
                    HTTPStatus.BAD_REQUEST
                )
            except (RuntimeError,subprocess.TimeoutExpired) as error:
                self.send_json(
                    {"error":str(error)},
                    HTTPStatus.BAD_GATEWAY
                )
            return
        if parsed.path == "/api/waterfall-live":
            q=parse_qs(parsed.query)
            try:
                self.send_json(waterfall_live_status(q.get("obs",[""])[0]))
            except (ValueError,subprocess.TimeoutExpired) as error:
                self.send_json({"error":str(error)},HTTPStatus.BAD_REQUEST)
            return
        if parsed.path == "/api/tle-current":
            q=parse_qs(parsed.query)
            try:
                self.send_json(fetch_current_tle(
                    q.get("norad",[""])[0]
                ))
            except ValueError as error:
                self.send_json(
                    {"error":str(error)},
                    HTTPStatus.BAD_REQUEST
                )
            return

        if parsed.path == "/api/next-pass":
            q=parse_qs(parsed.query)
            try:
                self.send_json(next_orbit_pass(
                    q.get("tle1",[""])[0],
                    q.get("tle2",[""])[0],
                    float(q.get("lat",[""])[0]),
                    float(q.get("lon",[""])[0]),
                    float(q.get("alt",["0"])[0]),
                    int(q.get("hours",["24"])[0]),
                    float(q.get("horizon",["0"])[0]),
                    q.get("start_ms",[None])[0],
                ))
            except (ValueError,TypeError) as error:
                self.send_json(
                    {"error":str(error)},
                    HTTPStatus.BAD_REQUEST
                )
            return

        if parsed.path == "/api/orbit-pass":
            q=parse_qs(parsed.query)
            try:
                self.send_json(orbit_pass(q.get("tle1",[""])[0],q.get("tle2",[""])[0],float(q.get("lat",[""])[0]),float(q.get("lon",[""])[0]),float(q.get("alt",["0"])[0]),float(q.get("start_ms",[""])[0]),float(q.get("end_ms",[""])[0]),int(q.get("step",["10"])[0])))
            except (ValueError,TypeError) as error:
                self.send_json({"error":str(error)},HTTPStatus.BAD_REQUEST)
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

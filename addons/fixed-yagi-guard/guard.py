"""fixed-yagi-guard: delete future observations that never enter the fixed Yagi window."""

import os
import re
import time
from datetime import datetime, timedelta, timezone

import ephem
import requests

API = os.environ.get("SATNOGS_NETWORK_API_URL", "https://network.satnogs.org/api/").rstrip("/") + "/"
STATION = os.environ["SATNOGS_STATION_ID"]
HEADERS = {"Authorization": "Token " + os.environ["SATNOGS_API_TOKEN"]}
AZ = float(os.environ["FIXED_YAGI_AZIMUTH"])
EL = float(os.environ["FIXED_YAGI_ELEVATION"])
TOL = float(os.environ["FIXED_YAGI_TOLERANCE"])
INTERVAL = int(os.environ.get("SATNOGS_NETWORK_API_QUERY_INTERVAL", "60"))
STEP = timedelta(seconds=10)
NEXT = re.compile(r'<([^>]+)>;\s*rel="next"')


def log(msg):
    print("fixed-yagi-guard: " + msg, flush=True)


def ts(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def future_observations():
    url = f"{API}observations/?ground_station={STATION}&status=future"
    while url:
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        yield from r.json()
        m = NEXT.search(r.headers.get("Link", ""))
        url = m.group(1) if m else None
        time.sleep(1)


def in_window(o):
    """True if the satellite is inside AZ±TOL and EL±TOL at any moment of the pass."""
    sat = ephem.readtle(o["tle0"], o["tle1"], o["tle2"])
    obs = ephem.Observer()
    obs.lat, obs.lon = str(o["station_lat"]), str(o["station_lng"])
    obs.elevation = o["station_alt"]
    t, end = ts(o["start"]), ts(o["end"])
    while t <= end:
        obs.date = t.replace(tzinfo=None)
        sat.compute(obs)
        az, el = float(sat.az) * 57.29578, float(sat.alt) * 57.29578
        if abs((az - AZ + 180) % 360 - 180) <= TOL and abs(el - EL) <= TOL:
            return True
        t += STEP
    return False


def check(keep):
    now = datetime.now(timezone.utc)
    for o in future_observations():
        if o["id"] in keep or ts(o["start"]) <= now:
            continue
        if in_window(o):
            keep.add(o["id"])
            continue
        r = requests.delete(f"{API}observations/{o['id']}/", headers=HEADERS, timeout=30)
        log(f"{o['id']} {o['tle0']} out of window AZ {AZ}±{TOL} EL {EL}±{TOL}, delete: HTTP {r.status_code}")
        time.sleep(1)


def main():
    log(f"station {STATION}, window AZ {AZ}±{TOL} EL {EL}±{TOL}, every {INTERVAL} s")
    keep = set()
    while True:
        try:
            check(keep)
        except Exception as e:  # network errors: try again next round
            log(f"error: {e}")
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()

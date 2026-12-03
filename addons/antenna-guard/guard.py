"""antenna-guard: delete future observations the antenna can never hear.

Fixed Yagi:   FIXED_YAGI_AZIMUTH / _ELEVATION / _TOLERANCE  - delete if the pass never enters the window.
Blocked view: BLOCKED_AZIMUTH_FROM / _TO / BLOCKED_ELEVATION - delete if the whole pass stays behind it.
"""

import os
import re
import time
from datetime import datetime, timedelta, timezone

import requests
from skyfield.api import EarthSatellite, load, wgs84

API = os.environ.get("SATNOGS_NETWORK_API_URL", "https://network.satnogs.org/api/").rstrip("/") + "/"
STATION = os.environ["SATNOGS_STATION_ID"]
HEADERS = {"Authorization": "Token " + os.environ["SATNOGS_API_TOKEN"]}
INTERVAL = int(os.environ.get("SATNOGS_NETWORK_API_QUERY_INTERVAL", "60"))
STEP = timedelta(seconds=10)
NEXT = re.compile(r'<([^>]+)>;\s*rel="next"')
TS = load.timescale(builtin=True)


def setting(*names):
    """All given env values as floats, or None if any of them is not set."""
    values = [os.environ.get(n, "").strip() for n in names]
    return [float(v) for v in values] if all(values) else None


YAGI = setting("FIXED_YAGI_AZIMUTH", "FIXED_YAGI_ELEVATION", "FIXED_YAGI_TOLERANCE")
BLOCKED = setting("BLOCKED_AZIMUTH_FROM", "BLOCKED_AZIMUTH_TO", "BLOCKED_ELEVATION")


def log(msg):
    print("antenna-guard: " + msg, flush=True)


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


def pass_track(o):
    """(azimuth, elevation) in degrees every STEP from start to end of the observation."""
    sat = EarthSatellite(o["tle1"], o["tle2"], o["tle0"], TS)
    here = wgs84.latlon(o["station_lat"], o["station_lng"], elevation_m=o["station_alt"])
    t, end = ts(o["start"]), ts(o["end"])
    while t <= end:
        alt, az, _ = (sat - here).at(TS.from_datetime(t)).altaz()
        yield az.degrees, alt.degrees
        t += STEP


def in_yagi(az, el):
    a, e, tol = YAGI
    return abs((az - a + 180) % 360 - 180) <= tol and abs(el - e) <= tol


def behind_block(az, el):
    start, stop, height = BLOCKED
    return (az - start) % 360 <= (stop - start) % 360 and el < height


def reason(o):
    """Why the observation can not be heard, or None if it can."""
    track = list(pass_track(o))
    if YAGI and not any(in_yagi(az, el) for az, el in track):
        return "AZ {}±{} EL {}±{} never reached".format(YAGI[0], YAGI[2], YAGI[1], YAGI[2])
    if BLOCKED and all(behind_block(az, el) for az, el in track):
        return "whole pass behind AZ {}-{} below EL {}".format(*BLOCKED)
    return None


def check(keep):
    now = datetime.now(timezone.utc)
    for o in future_observations():
        if o["id"] in keep or ts(o["start"]) <= now:
            continue
        why = reason(o)
        if why is None:
            keep.add(o["id"])
            continue
        r = requests.delete(f"{API}observations/{o['id']}/", headers=HEADERS, timeout=30)
        log(f"{o['id']} {o['tle0']}: {why}, delete: HTTP {r.status_code}")
        time.sleep(1)


def main():
    log(f"station {STATION}, yagi {YAGI}, blocked {BLOCKED}, every {INTERVAL} s")
    keep = set()
    while True:
        try:
            check(keep)
        except Exception as e:  # network errors: try again next round
            log(f"error: {e}")
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()

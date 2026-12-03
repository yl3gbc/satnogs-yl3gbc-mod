#!/usr/bin/env python3
import getpass, json, sys, urllib.error, urllib.request

USER = "yl3gbc"
REPO = "yl3gbc/satnogs-client"
SHORT = "SatNOGS client 2.2 with YL3GBC add-ons: SONIKS decoder chains, USP decoding, SONIKS-style waterfall"
FULL = """# SatNOGS client 2.2 with YL3GBC add-ons

Official SatNOGS client **2.2** (upstream commit `3638568`) with add-ons by YL3GBC.
Source: https://github.com/yl3gbc/satnogs-yl3gbc-mod (branch `upstream-addons`)

## Add-ons included

| Add-on | What it does |
|---|---|
| soniks-flowgraphs | Decoder flowgraphs and flowgraph dispatcher from SONIKS |
| soniks-satyaml | SONIKS satellite definitions for gr_satellites |
| usp-ladder | USP decoding |
| lora | LoRa decoder |
| grsat-samprate | gr_satellites gets the IQ sample rate from the flowgraph dispatcher, as in SONIKS; logs mode, baud, NORAD and sample rate |
| grsat-norad | gr_satellites gets the NORAD from the TLE, as in SONIKS, so satellites with a temporary SatNOGS NORAD (98xxx) are decoded |
| grsat-soniks | gr_satellites satellite selection as in SONIKS: USP ladder 1200-9600 with --syncword_threshold 20 --clk_bw 0.1 for GMSK USP, generic satyaml when the satellite has none, no gr_satellites for modes with their own decoder, sat.cfg |
| waterfall-soniks | Waterfall scale, contrast and colours as in SONIKS |
| gr-satellites | gr-satellites built from the latest upstream source (github.com/daniestevez/gr-satellites) |
| soniks-airspy | SoapyAirspy module built from source, replaces the Debian Airspy Soapy module |
| meteor-lrpt | METEOR-M LRPT image after the pass (meteor_demod + meteor_decode), as in SONIKS |
| imagedecode-soniks | Images from telemetry frames (Geoscan, StratoSat, Sputnix and others), as in SONIKS |
| sstv-soniks | SSTV from the pass audio for the SONIKS SSTV satellite list |
| sdrplay | SDRplay RSP1A: official SDRplay API 3.15.2 and SoapySDRPlay3, API service runs inside the container |
| antenna-guard | Deletes future observations the antenna can never hear: fixed Yagi window, or a blocked sector (house, trees) in front of a GP antenna; set in station.env |
| gnuradio-prefs | Presets the GNU Radio buffer factory, no shmat warning on first run |
| matplotlib-fix | Removes Debian's `mpl_toolkits/__init__.py` so matplotlib's mpl_toolkits import works |


## Documentation

- Add-ons and source: https://github.com/yl3gbc/satnogs-yl3gbc-mod/tree/upstream-addons
- SDRplay RSP1A setup: https://github.com/yl3gbc/satnogs-yl3gbc-mod/blob/upstream-addons/addons/sdrplay/README.md
- antenna-guard settings (station.env): https://github.com/yl3gbc/satnogs-yl3gbc-mod/blob/upstream-addons/addons/antenna-guard/README.md

## Usage

Pull the image:

    docker pull yl3gbc/satnogs-client:addons

In `docker-compose.yml`:

    image: yl3gbc/satnogs-client:addons

Station settings go in `station.env`, as for the official client.
"""


def call(method, url, data, token=None):
    req = urllib.request.Request(url, data=json.dumps(data).encode(), method=method,
                                 headers={"Content-Type": "application/json"})
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"{method} {url}: {e.code} {e.read().decode()[:300]}")


def saved_secret():
    import base64, os
    try:
        a = json.load(open(os.path.expanduser("~/.docker/config.json")))["auths"]["https://index.docker.io/v1/"]["auth"]
    except (OSError, KeyError):
        return None
    u, sec = base64.b64decode(a).decode().split(":", 1)
    return sec if u == USER else None


secret = saved_secret() or getpass.getpass("Docker Hub token: ")
tok = call("POST", "https://hub.docker.com/v2/auth/token",
           {"identifier": USER, "secret": secret})["access_token"]
r = call("PATCH", f"https://hub.docker.com/v2/repositories/{REPO}/",
         {"description": SHORT, "full_description": FULL}, tok)
print("OK:", r.get("description"))

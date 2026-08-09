#!/usr/bin/env python3

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
AMSAT = (
    ROOT
    / "amateur-satellite-database-source"
    / "data/amsat-active-frequencies.json"
)
MAVERIC = ROOT / "maveric-gss-source/gnuradio"
RUNTIME = ROOT / "satyaml-runtime/MANIFEST.tsv"
EXCLUDED = ROOT / "satyaml-excluded.tsv"
REPORT = (
    ROOT
    / "multisource-report"
    / "AMSAT_MISSING_STATUS.tsv"
)

SATELLITES_URL = (
    "https://db.satnogs.org/api/satellites/?format=json"
)
TRANSMITTERS_URL = (
    "https://db.satnogs.org/api/transmitters/?format=json"
)

def download_json(url):
    request = Request(
        url,
        headers={
            "User-Agent": "YL3GBC-SatYAML-audit/1.0",
            "Accept": "application/json",
        },
    )

    with urlopen(request, timeout=120) as response:
        data = json.load(response)

    if isinstance(data, dict) and "results" in data:
        return data["results"]

    return data

def read_manifest(path):
    result = {}

    with path.open(
        "r",
        encoding="utf-8",
        newline="",
    ) as handle:
        for row in csv.DictReader(
            handle,
            delimiter="\t",
        ):
            result[str(row["NORAD"])] = row

    return result

def read_excluded(path):
    result = set()

    if not path.exists():
        return result

    with path.open(
        "r",
        encoding="utf-8",
        newline="",
    ) as handle:
        for row in csv.DictReader(
            handle,
            delimiter="\t",
        ):
            result.add(str(row["NORAD"]))

    return result

runtime = read_manifest(RUNTIME)
excluded = read_excluded(EXCLUDED)

print("===== MAVERIC_GSS TRŪKSTOŠIE RUNTIME =====")

maveric_norads = {}

for path in sorted(MAVERIC.rglob("*.yml")):
    name = ""
    norad = ""

    for line in path.read_text(
        encoding="utf-8",
        errors="replace",
    ).splitlines():
        stripped = line.strip()

        if stripped.startswith("name:"):
            name = stripped.split(":", 1)[1].strip(
                " \"'"
            )

        if stripped.startswith("norad:"):
            norad = (
                stripped.split(":", 1)[1]
                .split("#", 1)[0]
                .strip()
            )

    if norad:
        maveric_norads.setdefault(
            norad,
            name,
        )

maveric_missing = []

for norad, name in sorted(
    maveric_norads.items(),
    key=lambda item: int(item[0]),
):
    if norad == "0":
        print(
            f"{norad}\t{name}\t"
            "NEPIEVIENOT — NAV NORAD"
        )
    elif norad in excluded:
        print(
            f"{norad}\t{name}\t"
            "NEPIEVIENOT — AIZLIEGTS"
        )
    elif norad not in runtime:
        maveric_missing.append((norad, name))
        print(
            f"{norad}\t{name}\t"
            "JAUNS KANDIDĀTS"
        )

if not maveric_missing:
    print("MAVERIC_GSS JAUNU NORAD NAV")

amsat_records = json.loads(
    AMSAT.read_text(encoding="utf-8")
)

amsat = {}

for record in amsat_records:
    norad = str(
        record.get("norad_id") or ""
    ).strip()

    if norad.isdigit():
        amsat.setdefault(norad, record)

missing = {
    norad: record
    for norad, record in amsat.items()
    if norad not in runtime
    and norad not in excluded
}

print()
print("SatNOGS satelītu datu saņemšana...")
satellites = download_json(SATELLITES_URL)
print("Saņemti satelīti:", len(satellites))

print("SatNOGS raidītāju datu saņemšana...")
transmitters = download_json(TRANSMITTERS_URL)
print("Saņemti raidītāji:", len(transmitters))

satellite_by_norad = {}

for satellite in satellites:
    norad = str(
        satellite.get("norad_cat_id") or ""
    ).strip()

    if norad:
        satellite_by_norad[norad] = satellite

transmitters_by_norad = defaultdict(list)

for transmitter in transmitters:
    norad = str(
        transmitter.get("norad_cat_id") or ""
    ).strip()

    if norad:
        transmitters_by_norad[norad].append(
            transmitter
        )

fieldnames = [
    "NORAD",
    "NOSAUKUMS",
    "SATELITA_STATUSS",
    "DECAY_DATE",
    "RAIDITAJI_KOPA",
    "AKTIVI_RAIDITAJI",
    "RAIDITAJU_STATUSI",
    "REZIMI",
    "BAUD",
    "LEMUMS",
    "IEMESLS",
]

rows = []

for norad, amsat_record in sorted(
    missing.items(),
    key=lambda item: int(item[0]),
):
    satellite = satellite_by_norad.get(norad)
    sat_transmitters = transmitters_by_norad[norad]

    if satellite is None:
        satellite_status = "NOT_FOUND"
        decay_date = ""
    else:
        satellite_status = str(
            satellite.get("status") or ""
        ).strip().lower()

        decay_date = str(
            satellite.get("decayed") or ""
        ).strip()

    active_transmitters = [
        transmitter
        for transmitter in sat_transmitters
        if str(
            transmitter.get("status") or ""
        ).strip().lower() == "active"
    ]

    transmitter_statuses = sorted({
        str(transmitter.get("status") or "")
        for transmitter in sat_transmitters
        if transmitter.get("status")
    })

    modes = sorted({
        str(transmitter.get("mode") or "")
        for transmitter in sat_transmitters
        if transmitter.get("mode")
    })

    baudrates = sorted({
        str(transmitter.get("baud") or "")
        for transmitter in sat_transmitters
        if transmitter.get("baud") is not None
    })

    if satellite_status in {
        "re-entered",
        "dead",
    }:
        decision = "EXCLUDE_PROPOSED"
        reason = "SATELLITE_" + (
            "REENTERED"
            if satellite_status == "re-entered"
            else "DEAD"
        )
    elif satellite_status == "future":
        decision = "REVIEW_KEEP"
        reason = "SATELLITE_FUTURE"
    elif satellite is None:
        decision = "REVIEW_KEEP"
        reason = "SATELLITE_NOT_FOUND_IN_DB"
    elif active_transmitters:
        decision = "KEEP_ACTIVE"
        reason = "ACTIVE_TRANSMITTER_FOUND"
    elif sat_transmitters:
        decision = "REVIEW_KEEP"
        reason = "TRANSMITTERS_INACTIVE"
    else:
        decision = "REVIEW_KEEP"
        reason = "NO_TRANSMITTER_RECORDS"

    rows.append({
        "NORAD": norad,
        "NOSAUKUMS": str(
            amsat_record.get("name") or ""
        ),
        "SATELITA_STATUSS": satellite_status,
        "DECAY_DATE": decay_date,
        "RAIDITAJI_KOPA": len(sat_transmitters),
        "AKTIVI_RAIDITAJI": len(
            active_transmitters
        ),
        "RAIDITAJU_STATUSI": ",".join(
            transmitter_statuses
        ),
        "REZIMI": ",".join(modes),
        "BAUD": ",".join(baudrates),
        "LEMUMS": decision,
        "IEMESLS": reason,
    })

REPORT.parent.mkdir(
    parents=True,
    exist_ok=True,
)

with REPORT.open(
    "w",
    encoding="utf-8",
    newline="",
) as handle:
    writer = csv.DictWriter(
        handle,
        fieldnames=fieldnames,
        delimiter="\t",
        lineterminator="\n",
    )

    writer.writeheader()
    writer.writerows(rows)

counts = Counter(
    row["LEMUMS"]
    for row in rows
)

print()
print("===== AMSAT STATUSA KOPSAVILKUMS =====")

for decision in sorted(counts):
    print(decision, counts[decision])

print()
print("===== SADEGUŠIE VAI MIRUŠIE =====")

hard_exclusions = [
    row
    for row in rows
    if row["LEMUMS"] == "EXCLUDE_PROPOSED"
]

if hard_exclusions:
    for row in hard_exclusions:
        print(
            row["NORAD"],
            row["NOSAUKUMS"],
            row["SATELITA_STATUSS"],
            row["DECAY_DATE"],
            row["IEMESLS"],
            sep="\t",
        )
else:
    print("NAV")

print()
print("===== DZĪVIE AR AKTĪVIEM RAIDĪTĀJIEM =====")

for row in rows:
    if row["LEMUMS"] == "KEEP_ACTIVE":
        print(
            row["NORAD"],
            row["NOSAUKUMS"],
            row["REZIMI"],
            row["BAUD"],
            sep="\t",
        )

print()
print("Atskaite:", REPORT)
print("AIZLIEGUMU SARAKSTS NAV MAINĪTS")

#!/usr/bin/env python3

import csv
import json
from collections import Counter
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
STATUS_REPORT = (
    ROOT
    / "multisource-report"
    / "AMSAT_MISSING_STATUS.tsv"
)
OUTPUT_REPORT = (
    ROOT
    / "multisource-report"
    / "AMSAT_ACTIVE_TRANSMITTERS.tsv"
)
TRANSMITTERS_URL = (
    "https://db.satnogs.org/api/transmitters/"
    "?format=json"
)

def download_json(url):
    request = Request(
        url,
        headers={
            "User-Agent": "YL3GBC-SatYAML-audit/1.0",
            "Accept": "application/json",
        },
    )

    with urlopen(
        request,
        timeout=120,
    ) as response:
        data = json.load(response)

    if isinstance(data, dict) and "results" in data:
        return data["results"]

    return data

with STATUS_REPORT.open(
    "r",
    encoding="utf-8",
    newline="",
) as handle:
    status_rows = list(
        csv.DictReader(
            handle,
            delimiter="\t",
        )
    )

active_satellites = {
    row["NORAD"]: row["NOSAUKUMS"]
    for row in status_rows
    if row["LEMUMS"] == "KEEP_ACTIVE"
}

print("SatNOGS raidītāju datu saņemšana...")
transmitters = download_json(TRANSMITTERS_URL)
print("Saņemti raidītāji:", len(transmitters))

digital_modes = {
    "AFSK",
    "BPSK",
    "DUV",
    "FSK",
    "GFSK",
    "GMSK",
    "MSK",
    "OQPSK",
    "QPSK",
}

analog_modes = {
    "AM",
    "CW",
    "FM",
    "FMN",
    "LSB",
    "USB",
}

def classify(mode):
    normalized = mode.upper().strip()

    if normalized == "LORA":
        return "LORA_REVIEW"

    if normalized in digital_modes:
        return "DIGITAL_REVIEW"

    if normalized in analog_modes:
        return "ANALOG_OR_CW"

    return "OTHER_REVIEW"

fieldnames = [
    "NORAD",
    "NOSAUKUMS",
    "UUID",
    "APRAKSTS",
    "TIPS",
    "REZIMS",
    "BAUD",
    "FREKVENCE_LOW",
    "FREKVENCE_HIGH",
    "STATUSS",
    "KLASE",
]

rows = []

for transmitter in transmitters:
    norad = str(
        transmitter.get("norad_cat_id") or ""
    ).strip()

    if norad not in active_satellites:
        continue

    status = str(
        transmitter.get("status") or ""
    ).strip().lower()

    if status != "active":
        continue

    mode = str(
        transmitter.get("mode") or ""
    ).strip()

    rows.append({
        "NORAD": norad,
        "NOSAUKUMS": active_satellites[norad],
        "UUID": str(
            transmitter.get("uuid") or ""
        ),
        "APRAKSTS": str(
            transmitter.get("description") or ""
        ).replace("\t", " "),
        "TIPS": str(
            transmitter.get("type") or ""
        ),
        "REZIMS": mode,
        "BAUD": str(
            transmitter.get("baud")
            if transmitter.get("baud") is not None
            else ""
        ),
        "FREKVENCE_LOW": str(
            transmitter.get("downlink_low")
            if transmitter.get("downlink_low") is not None
            else ""
        ),
        "FREKVENCE_HIGH": str(
            transmitter.get("downlink_high")
            if transmitter.get("downlink_high") is not None
            else ""
        ),
        "STATUSS": status,
        "KLASE": classify(mode),
    })

rows.sort(
    key=lambda row: (
        int(row["NORAD"]),
        row["FREKVENCE_LOW"],
        row["REZIMS"],
    )
)

with OUTPUT_REPORT.open(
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
    row["KLASE"]
    for row in rows
)

print()
print("===== AKTĪVO RAIDĪTĀJU KOPSAVILKUMS =====")

for category in sorted(counts):
    print(category, counts[category])

for category, title in [
    (
        "DIGITAL_REVIEW",
        "DIGITĀLIE SATYAML KANDIDĀTI",
    ),
    (
        "LORA_REVIEW",
        "LORA — ATSEVIŠĶAI PĀRBAUDEI",
    ),
    (
        "OTHER_REVIEW",
        "NEZINĀMIE REŽĪMI",
    ),
]:
    print()
    print(f"===== {title} =====")

    selected = [
        row
        for row in rows
        if row["KLASE"] == category
    ]

    if not selected:
        print("NAV")
        continue

    for row in selected:
        print(
            row["NORAD"],
            row["NOSAUKUMS"],
            row["REZIMS"],
            row["BAUD"] or "NAV",
            row["FREKVENCE_LOW"] or "NAV",
            row["APRAKSTS"],
            sep="\t",
        )

print()
print("===== ANALOGIE UN CW =====")

for row in rows:
    if row["KLASE"] == "ANALOG_OR_CW":
        print(
            row["NORAD"],
            row["NOSAUKUMS"],
            row["REZIMS"],
            row["FREKVENCE_LOW"] or "NAV",
            row["APRAKSTS"],
            sep="\t",
        )

print()
print("Atskaite:", OUTPUT_REPORT)

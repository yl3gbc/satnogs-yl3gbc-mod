#!/usr/bin/env python3

import argparse
import csv
import json
import os
import re
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen

ROOT = Path("/home/yl3gbc1/station2729/app")

SOURCE_DIRECTORIES = {
    "SONIKS": ROOT / "soniks-satyaml-source/satyaml",
    "GRSAT": ROOT / "gr-satellites-source/python/satyaml",
    "R2CLOUD": ROOT / "r2cloud-satyaml-generated",
    "SATS_RECEIVER": ROOT / "sats-receiver-source/satyaml",
    "LAUNCHES": ROOT / "launches-satyaml-source",
    "KENSAT": ROOT / "kensat-satyaml-generated",
}

EXCLUDED_PATH = ROOT / "satyaml-excluded.tsv"
REPORT_PATH = ROOT / "multisource-report/SATYAML_STATUS_ALL.tsv"

SATELLITES_URL = (
    "https://db.satnogs.org/api/satellites/?format=json"
)

TRANSMITTERS_URL = (
    "https://db.satnogs.org/api/transmitters/?format=json"
)

NORAD_RE = re.compile(
    r"^\s*norad:\s*([0-9]+)\s*(?:#.*)?$",
    re.MULTILINE,
)

NORAD_REMAP = {
    98864: 68506,  # AEPEX pagaidu NORAD -> īstais NORAD
}


NAME_RE = re.compile(
    r"^\s*name:\s*(.+?)\s*(?:#.*)?$",
    re.MULTILINE,
)

FREQUENCY_RE = re.compile(
    r"""^\s*frequency:\s*["']?([0-9.eE+\-]+)""",
    re.MULTILINE,
)

DEAD_SATELLITE_STATUSES = {
    "dead",
    "decayed",
    "re-entered",
    "reentered",
}

ALIVE_SATELLITE_STATUSES = {
    "alive",
    "operational",
}

INACTIVE_TRANSMITTER_STATUSES = {
    "inactive",
    "invalid",
}

ACTIVE_TRANSMITTER_STATUSES = {
    "active",
}

FREQUENCY_TOLERANCE_HZ = 25000


def clean_text(value):
    return (
        str(value or "")
        .replace("\t", " ")
        .replace("\r", " ")
        .replace("\n", " ")
        .strip()
    )


def fetch_all(url):
    records = []
    visited = set()

    while url:
        if url in visited:
            raise RuntimeError(
                f"SatNOGS API atkārtota lapa: {url}"
            )

        visited.add(url)
        last_error = None

        for attempt in range(1, 4):
            try:
                request = Request(
                    url,
                    headers={
                        "User-Agent":
                            "YL3GBC-SatYAML-status-check/1.0",
                        "Accept": "application/json",
                    },
                )

                with urlopen(
                    request,
                    timeout=120,
                ) as response:
                    payload = json.load(response)

                last_error = None
                break

            except Exception as error:
                last_error = error

                if attempt < 3:
                    time.sleep(5 * attempt)

        if last_error is not None:
            raise RuntimeError(
                f"SatNOGS API nav pieejams: "
                f"{type(last_error).__name__}: "
                f"{last_error}"
            ) from last_error

        if isinstance(payload, list):
            records.extend(payload)
            url = None
            continue

        if (
            isinstance(payload, dict)
            and isinstance(payload.get("results"), list)
        ):
            records.extend(payload["results"])

            next_url = payload.get("next")
            url = (
                urljoin(url, next_url)
                if next_url
                else None
            )
            continue

        raise RuntimeError(
            "Nezināma SatNOGS API atbildes struktūra"
        )

    return records


def read_sources():
    satellites = {}

    for source_name, directory in SOURCE_DIRECTORIES.items():
        if not directory.is_dir():
            continue

        for path in sorted(directory.rglob("*.yml")):
            text = path.read_text(
                encoding="utf-8",
            )

            norad_match = NORAD_RE.search(text)

            if not norad_match:
                raise RuntimeError(
                    f"NORAD nav atrasts: {path}"
                )

            norad = int(norad_match.group(1))
            norad = NORAD_REMAP.get(norad, norad)

            if norad not in satellites:
                satellites[norad] = {
                    "sources": set(),
                    "files": set(),
                    "frequencies": set(),
                    "name": "",
                }

            record = satellites[norad]
            record["sources"].add(source_name)
            record["files"].add(
                str(path.relative_to(directory))
            )

            name_match = NAME_RE.search(text)

            if name_match and not record["name"]:
                record["name"] = clean_text(
                    name_match.group(1)
                ).strip("\"'")

            for frequency_match in FREQUENCY_RE.finditer(
                text
            ):
                try:
                    frequency = int(
                        round(
                            float(
                                frequency_match.group(1)
                            )
                        )
                    )
                except ValueError:
                    continue

                if frequency > 0:
                    record["frequencies"].add(
                        frequency
                    )

    return satellites


def read_excluded():
    result = {}

    if not EXCLUDED_PATH.exists():
        return result

    with EXCLUDED_PATH.open(
        "r",
        encoding="utf-8",
        newline="",
    ) as handle:
        reader = csv.DictReader(
            handle,
            delimiter="\t",
        )

        for row in reader:
            value = clean_text(
                row.get("NORAD")
            )

            if value:
                result[int(value)] = row

    return result


def transmitter_norad(transmitter):
    value = transmitter.get("norad_cat_id")

    if value is None:
        satellite = transmitter.get("satellite")

        if isinstance(satellite, dict):
            value = satellite.get("norad_cat_id")

    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def transmitter_status(transmitter):
    return clean_text(
        transmitter.get("status")
    ).lower()


def transmitter_matches_frequency(
    transmitter,
    frequencies,
):
    if not frequencies:
        return True

    low = transmitter.get("downlink_low")
    high = transmitter.get("downlink_high")

    try:
        low = float(low)
    except (TypeError, ValueError):
        return False

    try:
        high = (
            float(high)
            if high is not None
            else low
        )
    except (TypeError, ValueError):
        high = low

    lower = min(low, high)
    upper = max(low, high)

    return any(
        lower - FREQUENCY_TOLERANCE_HZ
        <= frequency
        <= upper + FREQUENCY_TOLERANCE_HZ
        for frequency in frequencies
    )


def atomic_tsv_write(path, rows, fieldnames):
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary = path.with_name(
        f".{path.name}.tmp"
    )

    with temporary.open(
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

    os.replace(temporary, path)


def create_report(
    source_satellites,
    excluded,
    satellite_records,
    transmitter_records,
):
    satellite_by_norad = {}

    for satellite in satellite_records:
        try:
            norad = int(
                satellite.get("norad_cat_id")
            )
        except (TypeError, ValueError):
            continue

        satellite_by_norad[norad] = satellite

    transmitters_by_norad = defaultdict(list)

    for transmitter in transmitter_records:
        norad = transmitter_norad(
            transmitter
        )

        if norad is not None:
            transmitters_by_norad[norad].append(
                transmitter
            )

    all_norads = (
        set(source_satellites)
        | set(excluded)
    )

    rows = []

    for norad in sorted(all_norads):
        source = source_satellites.get(
            norad,
            {
                "sources": set(),
                "files": set(),
                "frequencies": set(),
                "name": "",
            },
        )

        satellite = satellite_by_norad.get(
            norad
        )

        transmitters = transmitters_by_norad.get(
            norad,
            [],
        )

        frequencies = sorted(
            source["frequencies"]
        )

        transmitter_statuses = sorted({
            transmitter_status(transmitter)
            or "unknown"
            for transmitter in transmitters
        })

        active_transmitters = [
            transmitter
            for transmitter in transmitters
            if transmitter_status(transmitter)
            in ACTIVE_TRANSMITTER_STATUSES
        ]

        matching_transmitters = [
            transmitter
            for transmitter in transmitters
            if transmitter_matches_frequency(
                transmitter,
                frequencies,
            )
        ]

        matching_active = [
            transmitter
            for transmitter in matching_transmitters
            if transmitter_status(transmitter)
            in ACTIVE_TRANSMITTER_STATUSES
        ]

        already_excluded = norad in excluded

        satellite_status = ""
        decay_date = ""
        api_name = ""

        if satellite:
            satellite_status = clean_text(
                satellite.get("status")
            ).lower()

            decay_date = clean_text(
                satellite.get("decayed")
            )

            api_name = clean_text(
                satellite.get("name")
            )

        name = (
            source["name"]
            or api_name
            or clean_text(
                excluded.get(
                    norad,
                    {},
                ).get("NOSAUKUMS")
            )
            or "NAV"
        )

        decision = "REVIEW_KEEP"
        reason = "STATUS_UNCLEAR"

        if already_excluded:
            decision = "EXCLUDED_EXISTING"
            reason = clean_text(
                excluded[norad].get(
                    "IEMESLS"
                )
            ) or "EXCLUDED"

        elif satellite is None:
            decision = "REVIEW_KEEP"
            reason = "SATELLITE_NOT_FOUND_IN_DB"

        elif (
            satellite_status
            in DEAD_SATELLITE_STATUSES
            or decay_date
        ):
            decision = "EXCLUDE_PROPOSED"
            reason = "SATELLITE_REENTERED"

        elif (
            satellite_status
            not in ALIVE_SATELLITE_STATUSES
        ):
            decision = "REVIEW_KEEP"
            reason = (
                "SATELLITE_STATUS_"
                + (
                    satellite_status.upper()
                    if satellite_status
                    else "UNKNOWN"
                )
            )

        elif matching_active:
            decision = "KEEP_ACTIVE"
            reason = "MATCHING_ACTIVE_TRANSMITTER"

        elif (
            matching_transmitters
            and all(
                transmitter_status(transmitter)
                in INACTIVE_TRANSMITTER_STATUSES
                for transmitter
                in matching_transmitters
            )
        ):
            decision = "EXCLUDE_PROPOSED"
            reason = (
                "MATCHING_TRANSMITTERS_INACTIVE"
            )

        elif (
            transmitters
            and not active_transmitters
            and all(
                transmitter_status(transmitter)
                in INACTIVE_TRANSMITTER_STATUSES
                for transmitter in transmitters
            )
        ):
            decision = "EXCLUDE_PROPOSED"
            reason = "ALL_TRANSMITTERS_INACTIVE"

        elif (
            active_transmitters
            and not matching_active
        ):
            decision = "REVIEW_KEEP"
            reason = (
                "ACTIVE_TRANSMITTER_FREQUENCY_MISMATCH"
            )

        elif not transmitters:
            decision = "REVIEW_KEEP"
            reason = "NO_TRANSMITTER_RECORDS"

        rows.append({
            "NORAD": str(norad),
            "NOSAUKUMS": clean_text(name),
            "AVOTI": ",".join(
                sorted(source["sources"])
            ),
            "SATELITA_STATUSS":
                satellite_status or "unknown",
            "DECAY_DATE": decay_date,
            "YAML_FREKVENCES": ",".join(
                str(value)
                for value in frequencies
            ),
            "RAIDITAJI_KOPA":
                str(len(transmitters)),
            "RAIDITAJU_STATUSI":
                ",".join(transmitter_statuses),
            "ATBILSTOSI_AKTIVI":
                str(len(matching_active)),
            "LEMUMS": decision,
            "IEMESLS": reason,
            "JAU_AIZLIEGTS":
                "true" if already_excluded
                else "false",
        })

    return rows


def apply_exclusions(rows, existing):
    fieldnames = [
        "NORAD",
        "NOSAUKUMS",
        "IEMESLS",
        "SATELITA_STATUSS",
        "RAIDITAJU_STATUSS",
        "DECAY_DATE",
        "PARBAUDITS",
    ]

    entries = {
        str(norad): dict(row)
        for norad, row in existing.items()
    }

    checked = datetime.now(
        timezone.utc
    ).date().isoformat()

    added = 0

    for row in rows:
        if row["LEMUMS"] != "EXCLUDE_PROPOSED":
            continue

        norad = row["NORAD"]

        if norad in entries:
            continue

        entries[norad] = {
            "NORAD": norad,
            "NOSAUKUMS": row["NOSAUKUMS"],
            "IEMESLS": row["IEMESLS"],
            "SATELITA_STATUSS":
                row["SATELITA_STATUSS"],
            "RAIDITAJU_STATUSS":
                row["RAIDITAJU_STATUSI"],
            "DECAY_DATE": row["DECAY_DATE"],
            "PARBAUDITS": checked,
        }

        added += 1

    output_rows = [
        entries[norad]
        for norad in sorted(
            entries,
            key=int,
        )
    ]

    atomic_tsv_write(
        EXCLUDED_PATH,
        output_rows,
        fieldnames,
    )

    return added


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Pārbauda visu SatYAML satelītu "
            "un raidītāju statusu"
        )
    )

    mode = parser.add_mutually_exclusive_group()

    mode.add_argument(
        "--dry-run",
        action="store_true",
        help="tikai izveido atskaiti",
    )

    mode.add_argument(
        "--apply",
        action="store_true",
        help="papildina aizliegumu sarakstu",
    )

    args = parser.parse_args()

    print("SatYAML avotu nolasīšana...")
    source_satellites = read_sources()
    excluded = read_excluded()

    print(
        "Unikāli NORAD avotos:",
        len(source_satellites),
    )

    print(
        "Esošajā aizliegumu sarakstā:",
        len(excluded),
    )

    print("SatNOGS satelītu datu saņemšana...")
    satellites = fetch_all(
        SATELLITES_URL
    )

    print(
        "Saņemti satelītu ieraksti:",
        len(satellites),
    )

    print("SatNOGS raidītāju datu saņemšana...")
    transmitters = fetch_all(
        TRANSMITTERS_URL
    )

    print(
        "Saņemti raidītāju ieraksti:",
        len(transmitters),
    )

    rows = create_report(
        source_satellites,
        excluded,
        satellites,
        transmitters,
    )

    report_fields = [
        "NORAD",
        "NOSAUKUMS",
        "AVOTI",
        "SATELITA_STATUSS",
        "DECAY_DATE",
        "YAML_FREKVENCES",
        "RAIDITAJI_KOPA",
        "RAIDITAJU_STATUSI",
        "ATBILSTOSI_AKTIVI",
        "LEMUMS",
        "IEMESLS",
        "JAU_AIZLIEGTS",
    ]

    atomic_tsv_write(
        REPORT_PATH,
        rows,
        report_fields,
    )

    counts = Counter(
        row["LEMUMS"]
        for row in rows
    )

    print("===== STATUSA KOPSAVILKUMS =====")

    for decision in sorted(counts):
        print(
            f"{decision}: {counts[decision]}"
        )

    proposed = counts.get(
        "EXCLUDE_PROPOSED",
        0,
    )

    print(
        "Jauni aizlieguma kandidāti:",
        proposed,
    )

    print(
        "Atskaite:",
        REPORT_PATH,
    )

    if args.apply:
        hard_exclusion_reasons = {
            "SATELLITE_REENTERED",
            "SATELLITE_DEAD",
        }

        hard_exclusion_rows = [
            row
            for row in rows
            if row["LEMUMS"] == "EXCLUDE_PROPOSED"
            and row["IEMESLS"] in hard_exclusion_reasons
        ]

        review_inactive_rows = [
            row
            for row in rows
            if row["IEMESLS"] in {
                "MATCHING_TRANSMITTERS_INACTIVE",
                "ALL_TRANSMITTERS_INACTIVE",
            }
        ]

        added = apply_exclusions(
            hard_exclusion_rows,
            excluded,
        )

        print(
            "Pastāvīgi izslēdzamie:",
            len(hard_exclusion_rows),
        )

        print(
            "Dzīvie ar inactive raidītājiem saglabāti:",
            len(review_inactive_rows),
        )

        print(
            "Aizliegumu sarakstam pievienoti:",
            added,
        )
    else:
        print(
            "DRY-RUN: aizliegumu saraksts "
            "nav mainīts."
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

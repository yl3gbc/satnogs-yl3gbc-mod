#!/usr/bin/env python3

import csv
import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path("/home/yl3gbc1/station2729/app")
OFFICIAL_REPO = ROOT / "gr-satellites-source"
OFFICIAL = OFFICIAL_REPO / "python/satyaml"
SONIKS_REPO = ROOT / "soniks-satyaml-source"
SONIKS = SONIKS_REPO / "satyaml"
R2CLOUD = ROOT / "r2cloud-satyaml-generated"
SATS_RECEIVER = ROOT / "sats-receiver-source/satyaml"
LAUNCHES = ROOT / "launches-satyaml-source"
KENSAT = ROOT / "kensat-satyaml-generated"
RUNTIME = ROOT / "satyaml-runtime"
EXCLUDED = ROOT / "satyaml-excluded.tsv"

NORAD_RE = re.compile(
    r"^\s*norad:\s*([0-9]+)\s*(?:#.*)?$",
    re.MULTILINE,
)


NORAD_REMAP = {
    98864: 68506,  # AEPEX pagaidu NORAD -> īstais NORAD
}


def read_norad(path):
    text = path.read_text(encoding="utf-8")
    match = NORAD_RE.search(text)

    if not match:
        raise RuntimeError(f"NORAD nav atrasts: {path}")

    norad = int(match.group(1))
    return NORAD_REMAP.get(norad, norad)



def copy_runtime_yaml(
    source_name,
    norad,
    source_path,
    target_path,
):
    source_text = source_path.read_text(
        encoding="utf-8",
    )
    source_match = NORAD_RE.search(source_text)

    if not source_match:
        raise RuntimeError(
            f"NORAD nav atrasts: {source_path}"
        )

    source_file_norad = int(source_match.group(1))

    if source_file_norad != norad:
        remapped_text, replacement_count = re.subn(
            r"^(\s*norad:\s*)[0-9]+"
            r"(\s*(?:#.*)?)$",
            lambda match: (
                f"{match.group(1)}{norad}"
                f"{match.group(2)}"
            ),
            source_text,
            count=1,
            flags=re.MULTILINE,
        )

        if replacement_count != 1:
            raise RuntimeError(
                f"NORAD pāradresācija neizdevās: "
                f"{source_path}"
            )

        target_path.write_text(
            remapped_text,
            encoding="utf-8",
        )
        shutil.copystat(
            source_path,
            target_path,
        )
        return

    if (
        source_name != "LAUNCHES"
        or norad != 98782
    ):
        shutil.copy2(source_path, target_path)
        return

    text = source_path.read_text(
        encoding="utf-8",
    )

    lines = text.splitlines(keepends=True)
    output_lines = []
    transmitter_count = 0

    for index, line in enumerate(lines):
        output_lines.append(line)

        clean_line = line.rstrip("\r\n")

        match = re.match(
            r"^(\s*)baudrate:\s*1135(?:\.0)?"
            r"\s*(?:#.*)?$",
            clean_line,
        )

        if not match:
            continue

        transmitter_count += 1
        indentation = match.group(1)
        indentation_size = len(indentation)

        has_af_carrier = False
        has_deviation = False

        following_index = index + 1

        while following_index < len(lines):
            following_line = lines[
                following_index
            ].rstrip("\r\n")

            if following_line.strip():
                following_indentation = (
                    len(following_line)
                    - len(following_line.lstrip())
                )

                if (
                    following_indentation
                    < indentation_size
                ):
                    break

            if re.match(
                rf"^{re.escape(indentation)}"
                r"af_carrier:\s*[0-9.]+"
                r"\s*(?:#.*)?$",
                following_line,
            ):
                has_af_carrier = True

            if re.match(
                rf"^{re.escape(indentation)}"
                r"deviation:\s*[0-9.]+"
                r"\s*(?:#.*)?$",
                following_line,
            ):
                has_deviation = True

            following_index += 1

        if line.endswith("\r\n"):
            newline = "\r\n"
        else:
            newline = "\n"

        if not line.endswith(("\n", "\r")):
            output_lines[-1] = line + newline

        if not has_af_carrier:
            output_lines.append(
                f"{indentation}"
                f"af_carrier: 1810{newline}"
            )

        if not has_deviation:
            output_lines.append(
                f"{indentation}"
                f"deviation: 565{newline}"
            )

    if transmitter_count == 0:
        raise RuntimeError(
            "NOKHCHO baudrate 1135 raidītāji "
            "nav atrasti"
        )

    text = "".join(output_lines)
    validated_lines = text.splitlines()
    validated_count = 0

    for index, line in enumerate(validated_lines):
        match = re.match(
            r"^(\s*)baudrate:\s*1135(?:\.0)?"
            r"\s*(?:#.*)?$",
            line,
        )

        if not match:
            continue

        indentation = match.group(1)
        indentation_size = len(indentation)
        af_carrier_valid = False
        deviation_valid = False

        following_index = index + 1

        while following_index < len(validated_lines):
            following_line = validated_lines[
                following_index
            ]

            if following_line.strip():
                following_indentation = (
                    len(following_line)
                    - len(following_line.lstrip())
                )

                if (
                    following_indentation
                    < indentation_size
                ):
                    break

            if re.match(
                rf"^{re.escape(indentation)}"
                r"af_carrier:\s*1810(?:\.0)?"
                r"\s*(?:#.*)?$",
                following_line,
            ):
                af_carrier_valid = True

            if re.match(
                rf"^{re.escape(indentation)}"
                r"deviation:\s*565(?:\.0)?"
                r"\s*(?:#.*)?$",
                following_line,
            ):
                deviation_valid = True

            following_index += 1

        if not (
            af_carrier_valid
            and deviation_valid
        ):
            raise RuntimeError(
                "NOKHCHO AFSK raidītājam trūkst "
                "af_carrier vai deviation"
            )

        validated_count += 1

    if validated_count != transmitter_count:
        raise RuntimeError(
            "NOKHCHO raidītāju validācijas "
            "skaits nesakrīt"
        )

    target_path.write_text(
        text,
        encoding="utf-8",
    )

    shutil.copystat(
        source_path,
        target_path,
    )


def collect(directory):
    result = {}

    for path in sorted(directory.rglob("*.yml")):
        norad = read_norad(path)
        result.setdefault(norad, []).append(path)

    return result


def read_excluded(path):
    result = {}

    if not path.exists():
        return result

    with path.open(
        "r",
        encoding="utf-8",
        newline="",
    ) as handle:
        reader = csv.DictReader(
            handle,
            delimiter="\t",
        )

        if (
            reader.fieldnames is None
            or "NORAD" not in reader.fieldnames
        ):
            raise RuntimeError(
                f"Nepareizs aizliegumu fails: {path}"
            )

        for row in reader:
            value = str(
                row.get("NORAD", "")
            ).strip()

            if not value:
                continue

            try:
                norad = int(value)
            except ValueError as error:
                raise RuntimeError(
                    f"Nepareizs NORAD aizliegumu failā: "
                    f"{value}"
                ) from error

            result[norad] = row

    return result


def commit_time(path):
    relative = path.relative_to(SONIKS_REPO)

    result = subprocess.run(
        [
            "git",
            "-C",
            str(SONIKS_REPO),
            "log",
            "-1",
            "--format=%ct",
            "--",
            str(relative),
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()

    return int(result) if result else 0


official = collect(OFFICIAL)
soniks = collect(SONIKS)
r2cloud = collect(R2CLOUD)
sats_receiver = collect(SATS_RECEIVER)
launches = collect(LAUNCHES)
kensat = collect(KENSAT)
excluded = read_excluded(EXCLUDED)

selected = {}
duplicates = []

for norad, files in soniks.items():
    if norad in excluded:
        continue

    if len(files) == 1:
        chosen = files[0]
    else:
        chosen = max(
            files,
            key=lambda path: (commit_time(path), path.name),
        )

        skipped = [
            path.name for path in files
            if path != chosen
        ]

        duplicates.append(
            f"{norad}: izvēlēts {chosen.name}; "
            f"izlaists {', '.join(skipped)}"
        )

    selected[norad] = ("SONIKS", chosen)

official_added = 0

for norad, files in official.items():
    if norad in excluded:
        continue

    if norad not in selected:
        selected[norad] = ("GRSAT", sorted(files)[0])
        official_added += 1

r2cloud_added = 0

for norad, files in r2cloud.items():
    if norad in excluded:
        continue

    if norad not in selected:
        selected[norad] = ("R2CLOUD", sorted(files)[0])
        r2cloud_added += 1

sats_receiver_added = 0

for norad, files in sats_receiver.items():
    if norad in excluded:
        continue

    if norad not in selected:
        selected[norad] = (
            "SATS_RECEIVER",
            sorted(files)[0],
        )
        sats_receiver_added += 1

launches_added = 0

for norad, files in launches.items():
    if norad in excluded:
        continue

    if norad not in selected:
        selected[norad] = (
            "LAUNCHES",
            sorted(files)[0],
        )
        launches_added += 1


kensat_added = 0

for norad, files in kensat.items():
    if norad in excluded:
        continue

    if norad not in selected:
        selected[norad] = (
            "KENSAT",
            sorted(files)[0],
        )
        kensat_added += 1

RUNTIME.mkdir(parents=True, exist_ok=True)

wanted = set()
used_names = {}
manifest = ["NORAD\tAVOTS\tFAILS"]

for norad, (source, path) in sorted(selected.items()):
    target_name = path.name

    if target_name in used_names:
        target_name = f"{norad}__{target_name}"

    used_names[target_name] = norad
    wanted.add(target_name)

    temporary = RUNTIME / f".{target_name}.tmp"
    target = RUNTIME / target_name

    copy_runtime_yaml(
        source,
        norad,
        path,
        temporary,
    )
    os.replace(temporary, target)

    manifest.append(
        f"{norad}\t{source}\t{target_name}"
    )

for old_file in RUNTIME.glob("*.yml"):
    if old_file.name not in wanted:
        old_file.unlink()

(RUNTIME / "MANIFEST.tsv").write_text(
    "\n".join(manifest) + "\n",
    encoding="utf-8",
)

(RUNTIME / "SONIKS_DUPLICATES.txt").write_text(
    "\n".join(duplicates) + "\n",
    encoding="utf-8",
)


all_source_norads = (
    set(official)
    | set(soniks)
    | set(r2cloud)
    | set(sats_receiver)
    | set(launches)
)

excluded_in_sources = (
    set(excluded)
    & all_source_norads
)

print(
    f"Aizliegtie NORAD sarakstā: "
    f"{len(excluded)}"
)
print(
    f"Aizliegtie NORAD pašreizējos avotos: "
    f"{len(excluded_in_sources)}"
)

print(f"SONIKS YAML faili: {sum(map(len, soniks.values()))}")
print(f"SONIKS unikāli NORAD: {len(soniks)}")
print(f"Oficiālie tikai trūkstošajiem NORAD: {official_added}")
print(f"R2cloud tikai trūkstošajiem NORAD: {r2cloud_added}")
print(
    "SATS_RECEIVER tikai trūkstošajiem NORAD: "
    f"{sats_receiver_added}"
)
print(
    "LAUNCHES tikai trūkstošajiem NORAD: "
    f"{launches_added}"
)
print(
    "LAUNCHES dublēto NORAD grupas: "
    f"{sum(len(files) > 1 for files in launches.values())}"
)
print(
    "KENSAT tikai trūkstošajiem NORAD: "
    f"{kensat_added}"
)
print(f"Runtime YAML faili: {len(selected)}")
print(f"SONIKS dublēto NORAD grupas: {len(duplicates)}")

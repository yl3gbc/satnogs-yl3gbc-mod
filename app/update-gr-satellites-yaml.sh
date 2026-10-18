#!/usr/bin/env bash

set -Eeuo pipefail

APP_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BASE="$(dirname -- "$APP_DIR")"
OFFICIAL_REPO="$BASE/app/gr-satellites-source"
SONIKS_REPO="$BASE/app/soniks-satyaml-source"
SATS_RECEIVER_REPO="$BASE/app/sats-receiver-source"
LAUNCHES_REPO="$BASE/app/launches-satyaml-source"
KENSAT_REPO="$BASE/app/kensat-source"
STATUS_CHECKER="$BASE/app/check-satyaml-status.py"
BUILDER="$BASE/app/build-satyaml-runtime.py"
RUNTIME="$BASE/app/satyaml-runtime"
LOG="$BASE/gr-satellites-update.log"
LOCK="/tmp/yl3gbc1-gr-satellites-update.lock"

runtime_digest() {
    if [[ ! -d "$RUNTIME" ]]; then
        printf '%s\n' "NAV"
        return
    fi

    find "$RUNTIME" -maxdepth 1 -type f \
        \( -name '*.yml' \
        -o -name 'MANIFEST.tsv' \
        -o -name 'SONIKS_DUPLICATES.txt' \) \
        -exec sha256sum {} + |
        LC_ALL=C sort |
        sha256sum |
        awk '{print $1}'
}

check_repository() {
    local repository="$1"
    local name="$2"

    if [[ ! -d "$repository/.git" ]]; then
        echo "KĻŪDA: $name repozitorijs nav atrasts: $repository"
        exit 1
    fi

    if [[ -n "$(git -C "$repository" status \
        --porcelain --untracked-files=no)" ]]; then
        echo "ATJAUNINĀŠANA IZLAISTA: $name ir izmaiņas Git izsekotajos failos."
        git -C "$repository" status --short
        exit 2
    fi
}

exec 9>"$LOCK"
flock -n 9 || exit 0

{
    echo "===== $(date --iso-8601=seconds) ====="

    check_repository "$OFFICIAL_REPO" "GR-SATELLITES"
    check_repository "$SONIKS_REPO" "SONIKS"
    check_repository "$SATS_RECEIVER_REPO" "SATS_RECEIVER"
    check_repository "$LAUNCHES_REPO" "LAUNCHES"
    check_repository "$KENSAT_REPO" "KENSAT"

    if [[ ! -x "$BUILDER" ]]; then
        echo "KĻŪDA: runtime būvētājs nav izpildāms: $BUILDER"
        exit 1
    fi

    if [[ ! -x "$STATUS_CHECKER" ]]; then
        echo "KĻŪDA: statusa pārbaudītājs nav izpildāms: $STATUS_CHECKER"
        exit 1
    fi

    OFFICIAL_BEFORE="$(git -C "$OFFICIAL_REPO" rev-parse --short HEAD)"
    SONIKS_BEFORE="$(git -C "$SONIKS_REPO" rev-parse --short HEAD)"
    SATS_RECEIVER_BEFORE="$(git -C "$SATS_RECEIVER_REPO" rev-parse --short HEAD)"
    LAUNCHES_BEFORE="$(git -C "$LAUNCHES_REPO" rev-parse --short HEAD)"
    KENSAT_BEFORE="$(git -C "$KENSAT_REPO" rev-parse --short HEAD)"
    RUNTIME_BEFORE="$(runtime_digest)"

    echo "GR-SATELLITES pirms atjaunināšanas: $OFFICIAL_BEFORE"
    echo "SONIKS pirms atjaunināšanas: $SONIKS_BEFORE"
    echo "SATS_RECEIVER pirms atjaunināšanas: $SATS_RECEIVER_BEFORE"
    echo "LAUNCHES pirms atjaunināšanas: $LAUNCHES_BEFORE"
    echo "KENSAT pirms atjaunināšanas: $KENSAT_BEFORE"

    git -C "$OFFICIAL_REPO" pull --ff-only origin main
    git -C "$SONIKS_REPO" pull --ff-only origin main
    git -C "$SATS_RECEIVER_REPO" pull --ff-only origin main
    git -C "$LAUNCHES_REPO" pull --ff-only origin main
    git -C "$KENSAT_REPO" pull --ff-only

    OFFICIAL_AFTER="$(git -C "$OFFICIAL_REPO" rev-parse --short HEAD)"
    SONIKS_AFTER="$(git -C "$SONIKS_REPO" rev-parse --short HEAD)"
    SATS_RECEIVER_AFTER="$(git -C "$SATS_RECEIVER_REPO" rev-parse --short HEAD)"
    LAUNCHES_AFTER="$(git -C "$LAUNCHES_REPO" rev-parse --short HEAD)"
    KENSAT_AFTER="$(git -C "$KENSAT_REPO" rev-parse --short HEAD)"

    echo "GR-SATELLITES pēc atjaunināšanas: $OFFICIAL_AFTER"
    echo "SONIKS pēc atjaunināšanas: $SONIKS_AFTER"
    echo "SATS_RECEIVER pēc atjaunināšanas: $SATS_RECEIVER_AFTER"
    echo "LAUNCHES pēc atjaunināšanas: $LAUNCHES_AFTER"
    echo "KENSAT pēc atjaunināšanas: $KENSAT_AFTER"

    "$STATUS_CHECKER" --apply
    "$BUILDER"

    if [[ ! -f "$RUNTIME/MANIFEST.tsv" ]]; then
        echo "KĻŪDA: runtime manifests nav izveidots."
        exit 1
    fi

    YAML_COUNT="$(
        find "$RUNTIME" -maxdepth 1 -type f -name '*.yml' |
        wc -l
    )"

    MANIFEST_COUNT="$(
        awk 'NR > 1 && NF { count++ } END { print count + 0 }' \
        "$RUNTIME/MANIFEST.tsv"
    )"

    DUPLICATE_NORAD_COUNT="$(
        awk 'NR > 1 && NF { print $1 }' "$RUNTIME/MANIFEST.tsv" |
        LC_ALL=C sort |
        uniq -d |
        wc -l
    )"

    echo "Runtime YAML faili: $YAML_COUNT"
    echo "Manifestā ierakstīti faili: $MANIFEST_COUNT"
    echo "Dublēti runtime NORAD: $DUPLICATE_NORAD_COUNT"

    if (( YAML_COUNT == 0 )); then
        echo "KĻŪDA: runtime mapē nav YAML failu."
        exit 1
    fi

    if (( YAML_COUNT != MANIFEST_COUNT )); then
        echo "KĻŪDA: YAML un manifesta failu skaits nesakrīt."
        exit 1
    fi

    if (( DUPLICATE_NORAD_COUNT != 0 )); then
        echo "KĻŪDA: runtime manifestā atrasti dublēti NORAD."
        exit 1
    fi

    RUNTIME_AFTER="$(runtime_digest)"

    if [[ "$RUNTIME_BEFORE" == "$RUNTIME_AFTER" ]]; then
        echo "Runtime YAML izmaiņu nav."
    else
        echo "RUNTIME YAML ATJAUNINĀTI."
        echo "Jaunie YAML būs pieejami nākamajiem novērojumiem."
    fi

    if [[ "$OFFICIAL_BEFORE" == "$OFFICIAL_AFTER" \
        && "$SONIKS_BEFORE" == "$SONIKS_AFTER" \
        && "$SATS_RECEIVER_BEFORE" == "$SATS_RECEIVER_AFTER" \
        && "$LAUNCHES_BEFORE" == "$LAUNCHES_AFTER" \
        && "$KENSAT_BEFORE" == "$KENSAT_AFTER" ]]; then
        echo "Avotu atjauninājumu nav."
    else
        echo "AVOTU REPOZITORIJI ATJAUNINĀTI."
    fi

    echo
} >>"$LOG" 2>&1

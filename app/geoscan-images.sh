#!/usr/bin/env bash

set -u

: "${SATNOGS_OUTPUT_PATH:=/tmp/.satnogs/data}"
: "${SATYAML_PATH:=/usr/lib/python3/dist-packages/satellites/satyaml}"

IMAGE_DECODE="/app/soniks-client-new-source/scripts/imagedecode.py"

ID="${1:-}"
TLE="${3:-}"
DATE="${4:-}"

if [[ -z "$ID" || -z "$TLE" || -z "$DATE" ]]; then
    echo "GEOSCAN ERROR: nav saņemti visi novērojuma parametri"
    exit 1
fi

NORAD="$(
    printf '%s\n' "$TLE" |
    sed -nE 's/.*"tle2"[[:space:]]*:[[:space:]]*"2[[:space:]]+([0-9]+).*/\1/p'
)"

if [[ -z "$NORAD" ]]; then
    echo "GEOSCAN ERROR: NORAD nav atrasts TLE datos"
    exit 1
fi

YAML_FILE="$(
    find "$SATYAML_PATH" -maxdepth 1 -type f -name '*.yml' \
        -exec grep -lE \
        "^[[:space:]]*norad:[[:space:]]*${NORAD}([[:space:]]|$)" \
        {} + 2>/dev/null |
    head -n 1
)"

if [[ -z "$YAML_FILE" ]]; then
    echo "GEOSCAN NAV: observation=$ID, NORAD=$NORAD, YAML fails nav atrasts"
    exit 0
fi

if ! grep -qE \
    '^[[:space:]]*framing:[[:space:]]*GEOSCAN([[:space:]]|$)' \
    "$YAML_FILE"
then
    exit 0
fi

KISS_FILE="/tmp/.satnogs/grsat_${ID}.kiss"

if [[ ! -s "$KISS_FILE" ]]; then
    echo "GEOSCAN NAV: observation=$ID, NORAD=$NORAD, KISS fails nav atrasts"
    exit 0
fi

if [[ ! -f "$IMAGE_DECODE" ]]; then
    echo "GEOSCAN ERROR: ImageDecode nav atrasts: $IMAGE_DECODE"
    exit 1
fi

mkdir -p "$SATNOGS_OUTPUT_PATH"

OUTPUT_PREFIX="${SATNOGS_OUTPUT_PATH}/data_${ID}_${DATE}_geoscan_"
IMAGE_PATTERN="data_${ID}_${DATE}_geoscan_*.jpg"

BEFORE_COUNT="$(
    find "$SATNOGS_OUTPUT_PATH" -maxdepth 1 -type f \
        -name "$IMAGE_PATTERN" | wc -l
)"

echo "GEOSCAN INFO: observation=$ID, NORAD=$NORAD, KISS=$KISS_FILE"

DECODE_STATUS=0

PYTHONDONTWRITEBYTECODE=1 \
/usr/bin/python3 \
    "$IMAGE_DECODE" \
    "$KISS_FILE" \
    "$NORAD" \
    "$OUTPUT_PREFIX" ||
DECODE_STATUS=$?

AFTER_COUNT="$(
    find "$SATNOGS_OUTPUT_PATH" -maxdepth 1 -type f \
        -name "$IMAGE_PATTERN" | wc -l
)"

if (( DECODE_STATUS != 0 )); then
    echo "GEOSCAN ERROR: dekoders beidzās ar kodu $DECODE_STATUS"
    exit "$DECODE_STATUS"
fi

if (( AFTER_COUNT > BEFORE_COUNT )); then
    echo "GEOSCAN SUCCESS: observation=$ID, izveidoti=$((AFTER_COUNT - BEFORE_COUNT)) attēli"
else
    echo "GEOSCAN NAV: observation=$ID, attēla paketes netika atrastas"
fi

exit 0

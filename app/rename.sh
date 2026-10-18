#!/bin/bash

set -eu

: "${METEOR_NORAD:=57166 59051}"
: "${SATNOGS_OUTPUT_PATH:=/tmp/.satnogs/data}"

ID="$2"
TLE="$4"

SATNAME=${TLE#*tle0\": \"}
SATNAME=${SATNAME%%\"*}

NORAD=${TLE#*tle2\": \"2 }
NORAD=${NORAD%% *}

if [[ " ${METEOR_NORAD} " == *" ${NORAD} "* ]]; then
    METEOR_OUTPUT="${SATNOGS_OUTPUT_PATH}/meteor_${ID}"
    FILLED_DIRECTORY="${METEOR_OUTPUT}/MSU-MR (Filled)"

    echo "METEOR RENAME: observation=$ID, NORAD=$NORAD, satellite=$SATNAME"

    if [[ ! -d "$FILLED_DIRECTORY" ]]; then
        echo "METEOR INFO: aizpildīto attēlu mape nav izveidota"
        exit 0
    fi

    mkdir -p "$SATNOGS_OUTPUT_PATH"

    shopt -s nullglob
    PNG_FILES=("$FILLED_DIRECTORY"/*.png)

    if (( ${#PNG_FILES[@]} == 0 )); then
        echo "METEOR INFO: PNG attēli nav atrasti"
        exit 0
    fi

    for FILE in "${PNG_FILES[@]}"; do
        FILE_NAME=${FILE##*/}
        NEW_FILE="${SATNOGS_OUTPUT_PATH}/data_${ID}_${FILE_NAME}"

        mv -- "$FILE" "$NEW_FILE"
        echo "METEOR IMAGE: $NEW_FILE"
    done
fi

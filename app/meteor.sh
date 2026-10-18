#!/bin/bash

set -eu

: "${METEOR_NORAD:=57166 59051}"
: "${SATNOGS_OUTPUT_PATH:=/tmp/.satnogs/data}"
: "${IQ_DUMP_FILENAME:=/tmp/.satnogs/iq.raw}"
: "${ENABLE_IQ_DUMP:=false}"
: "${METEOR_DELETE_IQ:=true}"

ID="$2"
TLE="$4"
DATE="$5"
BAUD="$6"
SCRIPT="$7"

SATNAME=${TLE#*tle0\": \"}
SATNAME=${SATNAME%%\"*}

NORAD=${TLE#*tle2\": \"2 }
NORAD=${NORAD%% *}

echo "METEOR INFO: observation=$ID, NORAD=$NORAD, satellite=$SATNAME, baud=$BAUD"

if [[ " ${METEOR_NORAD} " == *" ${NORAD} "* &&
      "${ENABLE_IQ_DUMP,,}" == "true" ]]; then

    METEOR_OUTPUT="${SATNOGS_OUTPUT_PATH}/meteor_${ID}"
    IQ_SOURCE=""

    mkdir -p "$METEOR_OUTPUT"
    sleep 5

    for IQ_CANDIDATE in "$IQ_DUMP_FILENAME" "${IQ_DUMP_FILENAME}"_cs16_*.raw; do
        if [[ -s "$IQ_CANDIDATE" ]]; then
            if [[ -z "$IQ_SOURCE" ]]; then
                IQ_SOURCE="$IQ_CANDIDATE"
            elif [[ "$IQ_CANDIDATE" -nt "$IQ_SOURCE" ]]; then
                IQ_SOURCE="$IQ_CANDIDATE"
            fi
        fi
    done

    if [[ -z "$IQ_SOURCE" ]]; then
        echo "METEOR ERROR: IQ fails nav atrasts: ${IQ_DUMP_FILENAME}_cs16_*.raw"
        exit 1
    fi

    echo "METEOR IQ: $IQ_SOURCE"

FIND_SAMP_RATE="/app/soniks-client-new-source/scripts/find_samp_rate.py"
SAMP_RATE=""

if [[ -f "$FIND_SAMP_RATE" ]]; then
    SAMP_RATE="$(
        /usr/bin/python3 "$FIND_SAMP_RATE" "$BAUD" "$SCRIPT" 2>/dev/null ||
        true
    )"
fi

if ! [[ "$SAMP_RATE" =~ ^[0-9]+$ ]]; then
    BAUD_INT="${BAUD%%.*}"

    if [[ "$BAUD_INT" =~ ^[0-9]+$ ]] && (( BAUD_INT >= 80000 )); then
        SAMP_RATE=320000
    else
        SAMP_RATE=160000
    fi
fi

echo "METEOR SAMPLE RATE: baud=$BAUD, script=$SCRIPT, samplerate=$SAMP_RATE"

    set +e
/app/satdump/satdump \
        meteor_m2-x_lrpt \
        baseband \
        "$IQ_SOURCE" \
        "$METEOR_OUTPUT" \
        # Sākotnējais 40000 režīms izmantoja 160000
    --samplerate "$SAMP_RATE" \
        --baseband_format s16 \
        --fill_missing \
        --max_fill_lines 100

SATDUMP_STATUS=$?
set -e

IMAGE_COUNT="$(
    find "$METEOR_OUTPUT" -type f \
        \( -iname "*.png" -o -iname "*.jpg" -o -iname "*.jpeg" \) \
        ! -iname "*raw.png" \
        -size +0c -print 2>/dev/null |
    wc -l
)"

DATASET_COMPLETE=0

if find "$METEOR_OUTPUT" -type f \
    -name "dataset.json" -size +0c -print -quit 2>/dev/null |
    grep -q .
then
    DATASET_COMPLETE=1
fi

if (( IMAGE_COUNT > 0 )); then
    echo "METEOR SUCCESS: observation=$ID, attēli=$IMAGE_COUNT"

    mkdir -p "$SATNOGS_OUTPUT_PATH"
    IMAGE_INDEX=0

    while IFS= read -r -d "" METEOR_IMAGE; do
        IMAGE_INDEX=$((IMAGE_INDEX + 1))
        IMAGE_NAME="$(basename -- "$METEOR_IMAGE")"
        SAFE_IMAGE_NAME="${IMAGE_NAME// /_}"
        UPLOAD_IMAGE="${SATNOGS_OUTPUT_PATH}/data_${ID}_${DATE}_${IMAGE_INDEX}_${SAFE_IMAGE_NAME}"

        mv -- "$METEOR_IMAGE" "$UPLOAD_IMAGE"
        echo "METEOR AUGŠUPIELĀDEI: $UPLOAD_IMAGE"
    done < <(
        find "$METEOR_OUTPUT" -type f \
            \( -iname "*.png" -o -iname "*.jpg" -o -iname "*.jpeg" \) \
            ! -iname "*raw.png" \
            -size +0c -print0
    )

    while IFS= read -r -d "" METEOR_FILE; do
        LOWER_FILE="${METEOR_FILE,,}"

        case "$LOWER_FILE" in
            *.png|*.jpg|*.jpeg)
                if [[ "$LOWER_FILE" != *raw.png ]]; then
                    continue
                fi
                ;;
        esac

        rm -f -- "$METEOR_FILE"
    done < <(find "$METEOR_OUTPUT" -type f -print0)

    find "$METEOR_OUTPUT" -depth -type d -empty -delete
elif (( DATASET_COMPLETE == 1 )); then
    echo "METEOR INFO: observation=$ID apstrādāts, bet attēls netika dekodēts."
    rm -rf -- "$METEOR_OUTPUT"
else
    echo "METEOR ERROR: SatDump nepabeidza apstrādi; IQ fails saglabāts: $IQ_SOURCE"

    if (( SATDUMP_STATUS == 0 )); then
        exit 1
    fi

    exit "$SATDUMP_STATUS"
fi

if [[ "${METEOR_DELETE_IQ,,}" == "true" ]]; then
    rm -f -- "$IQ_SOURCE"
    echo "METEOR IQ IZDZĒSTS: $IQ_SOURCE"
else
    echo "METEOR IQ SAGLABĀTS: $IQ_SOURCE"
fi

exit 0
fi

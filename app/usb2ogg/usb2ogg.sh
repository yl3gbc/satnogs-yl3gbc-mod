#!/bin/bash

set -eu

: "${USB_ENABLE:=false}"
: "${USB_NORAD:=68446}"
: "${SATNOGS_OUTPUT_PATH:=/tmp/.satnogs/data}"
: "${IQ_DUMP_FILENAME:=/tmp/.satnogs/iq.raw}"
: "${USB_APP_DIR:=/app/usb2ogg}"
: "${USB_FREQ_OFFSET:=-900.0}"
: "${USB_BANDWIDTH:=2600.0}"

ID="$2"
TLE="$4"
DATE="$5"
BAUD="$6"

SATNAME=${TLE#*tle0\": \"}
SATNAME=${SATNAME%%\"*}

NORAD=${TLE#*tle2\": \"2 }
NORAD=${NORAD%% *}

if [[ " ${USB_NORAD} " == *" ${NORAD} "* &&
      "${USB_ENABLE,,}" == "true" ]]; then

    echo "[USB2OGG] UPPER SIDE BAND pārveidošana sākta"
    echo "[USB2OGG] observation=$ID, NORAD=$NORAD, satellite=$SATNAME, baud=$BAUD"

    mkdir -p "$SATNOGS_OUTPUT_PATH"

    IQ_FILE=""

    for CANDIDATE in "${IQ_DUMP_FILENAME}"*; do
        [[ -f "$CANDIDATE" ]] || continue

        if [[ -z "$IQ_FILE" || "$CANDIDATE" -nt "$IQ_FILE" ]]; then
            IQ_FILE="$CANDIDATE"
        fi
    done

    if [[ -z "$IQ_FILE" || ! -s "$IQ_FILE" ]]; then
        echo "[USB2OGG] ERROR: IQ ieraksts nav atrasts"
        exit 1
    fi

    USB_WAV="${SATNOGS_OUTPUT_PATH}/usb.wav"
    MODIFIED_OGG="${SATNOGS_OUTPUT_PATH}/satnogs_${ID}_${DATE}_MOD.ogg"

    echo "[USB2OGG] IQ fails: $IQ_FILE"

    cd "$USB_APP_DIR"

    ./usb2ogg.py \
        --freq_offset "$USB_FREQ_OFFSET" \
        --bandwidth "$USB_BANDWIDTH" \
        "$IQ_FILE" \
        "$USB_WAV"

    ./sox \
        "$USB_WAV" \
        -C 10 \
        "$MODIFIED_OGG"

    echo "[USB2OGG] saglabāts: $MODIFIED_OGG"
    echo "[USB2OGG] oriģinālais SatNOGS audio ir saglabāts"
fi

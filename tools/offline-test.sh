#!/bin/sh
# Usage: [FORCE_NORAD=n] tools/offline-test.sh [f_offset]
BASE="$HOME/Satnogs/offline-test"
EXTRA=""
[ -n "$1" ] && EXTRA="--f_offset $1"
SATDIR=/usr/local/lib/python3.11/dist-packages/satellites/satyaml
CONV="import soundfile as sf, sys; d, r = sf.read(sys.argv[1]); d = d if d.ndim == 1 else d[:, 0]; sf.write('/data/in.wav', d, r, subtype='PCM_16'); print(r)"
JGET="import sys, json; d = json.load(sys.stdin); print(next((str(d[k]) for k in sys.argv[1:] if d.get(k)), ''))"
mkdir -p "$BASE/done"
for OGG in "$BASE"/inbox/*.ogg; do
    [ -f "$OGG" ] || continue
    F=$(basename "$OGG")
    ID=$(echo "$F" | cut -d_ -f2)
    NORAD="$FORCE_NORAD"
    TX=""
    if [ "${F#satnogs_}" != "$F" ]; then
        OBS=$(curl -s "https://network.satnogs.org/api/observations/$ID/")
        [ -z "$NORAD" ] && NORAD=$(echo "$OBS" | python3 -c "$JGET" norad_cat_id)
        TX=$(echo "$OBS" | python3 -c "$JGET" transmitter_uuid transmitter)
    fi
    [ -z "$NORAD" ] && { echo "$F: NORAD not found"; continue; }
    OUT="$BASE/results/$ID"
    mkdir -p "$OUT"
    RATE=$(docker run --rm --user "$(id -u):$(id -g)" -v "$BASE/inbox":/in -v "$OUT":/data --entrypoint python3 satnogs-client:addons -c "$CONV" "/in/$F") || continue
    SAT="$NORAD"
    if ! docker run --rm --entrypoint sh satnogs-client:addons -c "grep -qlw 'norad: $NORAD' $SATDIR/*.yml"; then
        SAT=""
        MODE=""
        if [ -n "$TX" ]; then
            DBTX=$(curl -s "https://db.satnogs.org/api/transmitters/$TX/")
            MODE=$(echo "$DBTX" | python3 -c "$JGET" mode)
            BAUD=$(echo "$DBTX" | python3 -c "$JGET" baud | cut -d. -f1)
        fi
        case "$MODE" in
            *FSK*|*GMSK*)
                FR="AX.25"
                [ "${BAUD:-0}" -ge 4800 ] && FR="AX.25 G3RUH"
                printf 'name: generic\nnorad: 0\ndata:\n  &tlm Telemetry:\n    unknown\ntransmitters:\n  generic:\n    frequency: 0\n    modulation: FSK\n    baudrate: %s\n    framing: %s\n    data:\n    - *tlm\n' "$BAUD" "$FR" > "$OUT/generic.yml"
                SAT=/data/generic.yml
                echo "$ID: no satyaml for $NORAD, generic FSK $BAUD $FR" ;;
        esac
    fi
    for SYS in satnogs:satnogs-client:addons soniks:satnogs-soniks-client:3.0.3; do
        NAME=${SYS%%:*}
        IMAGE=${SYS#*:}
        if [ -z "$SAT" ]; then
            echo "$ID NORAD $NORAD $NAME: satellite not found" | tee -a "$OUT/summary.txt"
            continue
        fi
        docker run --rm --user "$(id -u):$(id -g)" -v "$OUT":/data --entrypoint gr_satellites "$IMAGE" "$SAT" \
            --wavfile /data/in.wav --samp_rate "$RATE" $EXTRA \
            --kiss_out "/data/$NAME.kiss" --hexdump > "$OUT/$NAME.txt" 2>&1
        if grep -q "not found" "$OUT/$NAME.txt"; then R="satellite not found"; else R="$(grep -c "pdu length" "$OUT/$NAME.txt") frames"; fi
        echo "$ID NORAD $NORAD $NAME: $R" | tee -a "$OUT/summary.txt"
    done
    rm -f "$OUT/in.wav"
    mv "$OGG" "$BASE/done/"
done

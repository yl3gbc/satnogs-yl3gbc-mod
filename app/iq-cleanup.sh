#!/usr/bin/env bash

set -u

: "${IQ_DUMP_FILENAME:=/tmp/.satnogs/iq.raw}"

IQ_DIR="${IQ_DUMP_FILENAME%/*}"
IQ_NAME="${IQ_DUMP_FILENAME##*/}"
DELETED=0

[[ -d "$IQ_DIR" ]] || exit 0

while IFS= read -r -d '' IQ_FILE; do
    rm -f -- "$IQ_FILE"
    echo "IQ IZDZĒSTS: $IQ_FILE"
    ((DELETED += 1))
done < <(
    find "$IQ_DIR" -maxdepth 1 -type f \
        \( -name "$IQ_NAME" \
        -o -name "${IQ_NAME}_cs16_*.raw" \
        -o -name "${IQ_NAME}.meteor" \) \
        -print0
)

echo "IQ CLEANUP: izdzēsti=$DELETED"
exit 0

#!/usr/bin/env bash

set -u
umask 022

: "${SATNOGS_OUTPUT_PATH:=/tmp/.satnogs/data}"
: "${IMAGE_ARCHIVE_PATH:=/satnogs-iq/images}"

ID="${1:-}"
DATE="${4:-}"

if [[ -z "$ID" ]]; then
    echo "ATTĒLU ARHĪVS ERROR: observation ID nav saņemts"
    exit 1
fi

SAFE_DATE="${DATE//:/-}"
DESTINATION="${IMAGE_ARCHIVE_PATH}/${ID}_${SAFE_DATE}"
COPIED=0

while IFS= read -r -d '' IMAGE_FILE; do
    mkdir -p "$DESTINATION"
    cp -p -- "$IMAGE_FILE" "$DESTINATION/"
    echo "ATTĒLS SAGLABĀTS: $DESTINATION/$(basename "$IMAGE_FILE")"
    ((COPIED += 1))
done < <(
    {
        find "$SATNOGS_OUTPUT_PATH" -maxdepth 1 -type f \
            \( -iname "*${ID}*.jpg" \
            -o -iname "*${ID}*.jpeg" \
            -o -iname "*${ID}*.png" \
            -o -iname "*${ID}*.webp" \) \
            -print0 2>/dev/null

        find "$SATNOGS_OUTPUT_PATH/meteor_${ID}" -maxdepth 4 -type f \
            \( -iname "*.jpg" \
            -o -iname "*.jpeg" \
            -o -iname "*.png" \
            -o -iname "*.webp" \) \
            -print0 2>/dev/null
    }
)

if (( COPIED > 0 )); then
    echo "ATTĒLU ARHĪVS: observation=$ID, saglabāti=$COPIED"
else
    echo "ATTĒLU ARHĪVS: observation=$ID, attēlu nav"
fi

exit 0

#!/bin/sh
# Starts the guard in the background when FIXED_YAGI_* or BLOCKED_* values are set in station.env.
if [ -z "$FIXED_YAGI_AZIMUTH" ] && [ -z "$BLOCKED_AZIMUTH_FROM" ]; then
    echo "antenna-guard: FIXED_YAGI_* and BLOCKED_* not set, not started"
    exit 0
fi
PY=$(head -n 1 /usr/local/bin/satnogs-client | sed 's/^#!//')
"$PY" /usr/local/src/satnogs-addons/antenna-guard/guard.py &
exit 0

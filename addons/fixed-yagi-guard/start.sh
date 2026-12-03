#!/bin/sh
# Starts the guard in the background only when all FIXED_YAGI_* values are set in station.env.
if [ -z "$FIXED_YAGI_AZIMUTH" ] || [ -z "$FIXED_YAGI_ELEVATION" ] || [ -z "$FIXED_YAGI_TOLERANCE" ]; then
    echo "fixed-yagi-guard: FIXED_YAGI_* not set, not started"
    exit 0
fi
PY=$(head -n 1 /usr/local/bin/satnogs-client | sed 's/^#!//')
"$PY" /usr/local/src/satnogs-addons/fixed-yagi-guard/guard.py &
exit 0

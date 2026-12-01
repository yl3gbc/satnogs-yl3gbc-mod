#!/bin/sh
# SDRplay API service inside the container, started before satnogs-client.
/usr/local/bin/sdrplay_apiService > /tmp/sdrplay_apiService.log 2>&1 &
PID=$!
# The API service needs a few seconds before the device is found.
sleep 5
if kill -0 "$PID" 2>/dev/null; then
    echo "sdrplay_apiService running (pid $PID)"
else
    echo "sdrplay_apiService stopped, see /tmp/sdrplay_apiService.log:" >&2
    cat /tmp/sdrplay_apiService.log >&2
fi
exit 0

#!/bin/sh
set -e
for a in $(cat /etc/satnogs-addons); do
    s="/usr/local/src/satnogs-addons/$a/start.sh"
    if [ -x "$s" ]; then
        echo "Starting add-on: $a"
        "$s"
    fi
done
exec "$@"

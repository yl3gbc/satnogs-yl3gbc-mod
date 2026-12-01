#!/bin/sh
set -e
F="$HOME/Satnogs/station.env"
if [ -n "$(tail -c1 "$F")" ]; then
    echo >> "$F"
fi
if ! grep -q '^ENABLE_IQ_DUMP=' "$F"; then
    echo 'ENABLE_IQ_DUMP=True' >> "$F"
fi
if ! grep -q '^IQ_DUMP_FILENAME=' "$F"; then
    echo 'IQ_DUMP_FILENAME=/var/lib/satnogs-client/iq.raw' >> "$F"
fi
grep -c '^ENABLE_IQ_DUMP=\|^IQ_DUMP_FILENAME=' "$F"


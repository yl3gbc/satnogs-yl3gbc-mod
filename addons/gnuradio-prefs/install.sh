#!/bin/sh
set -e
H=$(getent passwd 500 | cut -d: -f6)
[ -n "$H" ] && [ -d "$H" ] || { echo "User 500 home not found" >&2; exit 1; }
mkdir -p "$H/.gnuradio/prefs"
printf 'gr::vmcircbuf_mmap_shm_open_factory' > "$H/.gnuradio/prefs/vmcircbuf_default_factory"
chown -R --reference="$H" "$H/.gnuradio"

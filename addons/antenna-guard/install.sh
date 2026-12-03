#!/bin/sh
# Nothing to build: guard.py runs with the satnogs-client Python (ephem and requests are already there).
set -e
PY=$(head -n 1 /usr/local/bin/satnogs-client | sed 's/^#!//')
"$PY" -c "import ephem, requests"

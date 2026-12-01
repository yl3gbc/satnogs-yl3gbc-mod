#!/bin/sh
set -e
SRC="$(dirname "$0")/satyaml/satyaml"
DST=$(python3 -c "import satellites, os; print(os.path.join(os.path.dirname(satellites.__file__), 'satyaml'))")
if [ ! -d "$SRC" ]; then
    echo "soniks-satyaml submodule not checked out: $SRC" >&2
    exit 1
fi
cp "$SRC"/*.yml "$DST"/
echo "Installed $(ls "$SRC"/*.yml | wc -l) Soniks satyaml files into $DST"

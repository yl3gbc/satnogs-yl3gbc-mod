#!/bin/sh
set -e
D=$(dirname "$0")
S=/usr/local/share/soniks-satyaml
install -D -m 644 -t "$S" "$D"/../soniks-satyaml/satyaml/satyaml/*.yml
P=$(head -1 "$(command -v satnogs-client)" | cut -c3-)
"$P" "$D/patch.py" "$S" "$D/soniks_file.py"
"$P" -c "import satnogsclient.radio.grsat"

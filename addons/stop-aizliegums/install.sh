#!/bin/sh
set -e
D=$(dirname "$0")
P=$(head -1 "$(command -v satnogs-client)" | cut -c3-)
"$P" -c "import sys, satnogsclient.radio.grsat as g; open(g.__file__, 'a').write(open(sys.argv[1]).read())" "$D/stop.py"
"$P" -c "import satnogsclient.radio.grsat"

#!/bin/sh
set -e
D=$(dirname "$0")
P=$(head -1 "$(command -v satnogs-client)" | cut -c3-)
PKG=$("$P" -c "import satnogsclient,os;print(os.path.dirname(satnogsclient.__file__))")
SATYAML=$(python3 -c "import satellites,os;print(os.path.dirname(satellites.__file__))")/satyaml
[ -d "$SATYAML" ] || { echo "satyaml dir not found" >&2; exit 1; }
sed "s|@SATYAML_DIR@|$SATYAML|" "$D/grsat.py" > "$PKG/radio/grsat.py"
install -m 644 "$D/../soniks-satyaml/satyaml/sat.cfg" /usr/local/bin/sat.cfg
"$P" - "$PKG/observer/observer.py" <<'PY'
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
old = "            sample_rate,\n        )\n        self.grsat.start_gr_satellites()"
new = "            sample_rate,\n            mode=self.mode,\n            baud=self.baud,\n        )\n        self.grsat.start_gr_satellites()"
if s.count(old) != 1:
    sys.exit("observer.py: GrSat call not found exactly once")
open(p, 'w', encoding='utf-8').write(s.replace(old, new))
PY
"$P" -c "import satnogsclient.radio.grsat, satnogsclient.observer.observer"

#!/bin/sh
set -e
D=$(dirname "$0")
P=$(head -1 "$(command -v satnogs-client)" | cut -c3-)
PKG=$("$P" -c "import satnogsclient,os;print(os.path.dirname(satnogsclient.__file__))")
grep -q "waterfall-soniks" "$PKG/waterfall.py" && { echo "already patched" >&2; exit 1; }
cat "$D/patch.py" >> "$PKG/waterfall.py"
"$P" -c "import satnogsclient.waterfall as w; assert w.Waterfall.plot.__name__ == '_soniks_plot'; print('waterfall-soniks ok')"

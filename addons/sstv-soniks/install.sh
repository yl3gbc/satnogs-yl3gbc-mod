#!/bin/sh
set -e
D=$(dirname "$0")
apt-get update
apt-get install -qy --no-install-recommends python3-pip
pip install --no-cache-dir --break-system-packages numpy==1.26.4 pillow==11.1.0
apt-get purge -qy python3-pip
rm -rf /var/lib/apt/lists/*
mkdir -p /usr/local/lib/python3.11/dist-packages
tar -C "$D" -cf - sstv | tar -C /usr/local/lib/python3.11/dist-packages -xf -
rm -rf /usr/local/lib/python3.11/dist-packages/sstv/__pycache__
printf '#!/usr/bin/python3\nfrom sstv.__main__ import main\nraise SystemExit(main())\n' > /usr/local/bin/sstv
chmod 0755 /usr/local/bin/sstv
P=$(head -1 "$(command -v satnogs-client)" | cut -c3-)
PKG=$("$P" -c "import satnogsclient,os;print(os.path.dirname(satnogsclient.__file__))")
install -m 644 "$D/sstv_soniks.py" "$PKG/radio/sstv_soniks.py"
"$P" "$D/patch.py" "$PKG"
sstv --help > /dev/null
python3 -c "import numpy, PIL; print(numpy.__version__, PIL.__version__)"

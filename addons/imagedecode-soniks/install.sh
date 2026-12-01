#!/bin/sh
set -e
D=$(dirname "$0")
apt-get update
apt-get install -qy --no-install-recommends git make gcc
git init -q /tmp/ssdv
git -C /tmp/ssdv fetch -q --depth 1 https://github.com/daniestevez/ssdv.git 8c726f57ec60b1f35ee32d72b4c3ce2c790a41fa
git -C /tmp/ssdv checkout -q FETCH_HEAD
make -C /tmp/ssdv
install -D /tmp/ssdv/ssdv /usr/local/bin/ssdv
rm -rf /tmp/ssdv /var/lib/apt/lists/*
P=$(head -1 "$(command -v satnogs-client)" | cut -c3-)
SITE=$("$P" -c "import satnogsclient,os;print(os.path.dirname(os.path.dirname(satnogsclient.__file__)))")
install -m 644 "$D/kiss.py" "$SITE/soniks_kiss.py"
sed -e 's/^from soniks_client.decoders.kiss import parse_kiss_frames$/from soniks_kiss import parse_kiss_frames/' \
    -e 's/^from soniks_client.decoders.ssdv import DECODED, TIMEOUT$/import re\nDECODED = re.compile(rb"Read (\\d+) packets")\nTIMEOUT = 60/' \
    "$D/imagedecode.py" > "$SITE/imagedecode.py"
"$P" -c "import imagedecode; print(imagedecode.ImageDecode)"

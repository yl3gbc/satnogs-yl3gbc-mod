#!/bin/sh
set -e
D=$(dirname "$0")
apt-get update
apt-get install -qy --no-install-recommends git cmake g++ make libpng-dev
fetch() { git init -q "/tmp/$1" && git -C "/tmp/$1" fetch -q --depth 1 "$2" "$3" && git -C "/tmp/$1" checkout -q FETCH_HEAD; }
fetch meteor_demod https://github.com/dbdexter-dev/meteor_demod.git bf8f6eb14b1abd952c7ec46b4a9b6e64d4d4d885
fetch meteor_decode https://github.com/dbdexter-dev/meteor_decode.git e7ca456ea969dc4834b5544c3789de1dd5d2f663
for p in meteor_demod meteor_decode; do
    cmake -S "/tmp/$p" -B "/tmp/$p/build" -DCMAKE_INSTALL_PREFIX=/usr/local -DCMAKE_BUILD_TYPE=Release
    cmake --build "/tmp/$p/build" --target install/strip -- -j"$(nproc)"
done
rm -rf /tmp/meteor_demod /tmp/meteor_decode /var/lib/apt/lists/*
P=$(head -1 "$(command -v satnogs-client)" | cut -c3-)
PKG=$("$P" -c "import satnogsclient,os;print(os.path.dirname(satnogsclient.__file__))")
install -m 644 "$D/lrpt.py" "$PKG/radio/lrpt.py"
"$P" "$D/patch.py" "$PKG"
"$P" -c "import satnogsclient.radio.lrpt, satnogsclient.radio.grsat, satnogsclient.radio.flowgraphs"

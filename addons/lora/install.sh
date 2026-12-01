#!/bin/sh
set -e
D=$(dirname "$0")
apt-get update
apt-get install -qy --no-install-recommends cmake g++ make
cmake -S "$D/gr-lora-soniks" -B /tmp/gr-lora-build -DCMAKE_INSTALL_PREFIX=/usr/local -DCMAKE_BUILD_TYPE=Release
cmake --build /tmp/gr-lora-build -j"$(nproc)"
cmake --install /tmp/gr-lora-build
ldconfig
rm -rf /tmp/gr-lora-build /var/lib/apt/lists/*

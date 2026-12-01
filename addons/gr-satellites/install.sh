#!/bin/sh
set -e
apt-get update
apt-get install -qy --no-install-recommends git cmake g++ make
git clone --depth 1 https://github.com/daniestevez/gr-satellites.git /tmp/gr-satellites
cmake -S /tmp/gr-satellites -B /tmp/gr-satellites/build -DCMAKE_INSTALL_PREFIX=/usr/local -DCMAKE_BUILD_TYPE=Release
cmake --build /tmp/gr-satellites/build -j"$(nproc)"
cmake --install /tmp/gr-satellites/build
ldconfig
rm -rf /tmp/gr-satellites /var/lib/apt/lists/*

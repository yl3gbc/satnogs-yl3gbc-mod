#!/bin/sh
set -e
D=$(dirname "$0")
apt-get update
apt-get install -qy --no-install-recommends cmake g++ make pkg-config libairspy-dev libusb-1.0-0-dev libfmt-dev libsoapysdr-dev
rm -f /usr/lib/x86_64-linux-gnu/SoapySDR/modules0.8/libairspySupport.so
cmake -S "$D/SoapyAirspy" -B /tmp/soapyairspy-build -DCMAKE_INSTALL_PREFIX=/usr -DCMAKE_BUILD_TYPE=Release
cmake --build /tmp/soapyairspy-build -j"$(nproc)"
cmake --install /tmp/soapyairspy-build
N=$(find /usr/lib -name 'libairspySupport*.so' | wc -l)
[ "$N" -eq 1 ] || { echo "Expected 1 Airspy Soapy module, found $N" >&2; exit 1; }
rm -rf /tmp/soapyairspy-build /var/lib/apt/lists/*

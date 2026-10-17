#!/bin/sh
set -e
ADDON_DIR=$(dirname "$0")
RUN_FILE=$(ls "$ADDON_DIR"/SDRplay_RSP_API-Linux-*.run 2>/dev/null | head -n 1)
if [ -z "$RUN_FILE" ]; then
    echo "SDRplay API .run not found in $ADDON_DIR" >&2
    exit 1
fi

WORK=/tmp/sdrplay-api
sh "$RUN_FILE" --noexec --target "$WORK"

case "$(uname -m)" in
    x86_64) ARCHES="x86_64 amd64" ;;
    aarch64) ARCHES="aarch64 arm64" ;;
    *) ARCHES="$(uname -m)" ;;
esac

LIB=""
SVC=""
for d in $ARCHES; do
    [ -z "$LIB" ] && LIB=$(find "$WORK" -path "*/$d/*" -name 'libsdrplay_api.so.*' | head -n 1)
    [ -z "$SVC" ] && SVC=$(find "$WORK" -path "*/$d/*" -name 'sdrplay_apiService' | head -n 1)
done
if [ -z "$LIB" ] || [ -z "$SVC" ]; then
    echo "SDRplay API library or service not found for $(uname -m)" >&2
    exit 1
fi

install -m 644 "$LIB" /usr/local/lib/
ln -sf "$(basename "$LIB")" /usr/local/lib/libsdrplay_api.so.3
ln -sf libsdrplay_api.so.3 /usr/local/lib/libsdrplay_api.so
install -d /usr/local/include
install -m 644 "$WORK"/inc/*.h /usr/local/include/
install -m 755 "$SVC" /usr/local/bin/sdrplay_apiService
ldconfig
rm -rf "$WORK"

apt-get update
apt-get install -qy --no-install-recommends git cmake g++ make libsoapysdr-dev
git clone --depth 1 https://github.com/pothosware/SoapySDRPlay3.git /tmp/SoapySDRPlay3
cmake -S /tmp/SoapySDRPlay3 -B /tmp/SoapySDRPlay3/build -DCMAKE_INSTALL_PREFIX=/usr -DCMAKE_BUILD_TYPE=Release
cmake --build /tmp/SoapySDRPlay3/build -j"$(nproc)"
cmake --install /tmp/SoapySDRPlay3/build
rm -rf /tmp/SoapySDRPlay3
rm -rf /var/lib/apt/lists/*

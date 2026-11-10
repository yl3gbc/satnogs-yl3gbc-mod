#!/bin/sh
set -e
D=$(dirname "$0")
apt-get update
apt-get install -qy --no-install-recommends cmake g++ make
cmake -S "$D/gr-lora-soniks" -B /tmp/gr-lora-build -DCMAKE_INSTALL_PREFIX=/usr/local -DCMAKE_BUILD_TYPE=Release
cmake --build /tmp/gr-lora-build -j"$(nproc)"
cmake --install /tmp/gr-lora-build
ldconfig
SAT=$(python3 -c "import gnuradio.satnogs, os; print(os.path.dirname(gnuradio.satnogs.__file__))")
install -m 644 "$D/lora_frames.py" "$SAT/lora_frames.py"
grep -q "lora_frames" "$SAT/__init__.py" || echo "from .lora_frames import lora_frames" >> "$SAT/__init__.py"
install -m 755 "$D/satnogs_lora_decoder.py" /usr/bin/satnogs_lora_decoder.py
rm -rf /tmp/gr-lora-build /var/lib/apt/lists/*

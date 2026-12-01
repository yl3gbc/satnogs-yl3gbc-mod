#!/bin/sh
set -e
D=$(dirname "$0")
SAT=$(python3 -c "import gnuradio.satnogs, os; print(os.path.dirname(gnuradio.satnogs.__file__))")
for b in genesis_deframer geoscan_uslp_deframer; do
    install -m 644 "$D/gr-soniks/python/satnogs/$b.py" "$SAT/$b.py"
    grep -q "from .$b import $b" "$SAT/__init__.py" || echo "from .$b import $b" >> "$SAT/__init__.py"
    install -m 644 "$D/gr-soniks/grc/satnogs_$b.block.yml" /usr/share/gnuradio/grc/blocks/
done
case " $ADDONS " in
    *" lora "*) ;;
    *) sed -i '/lora_decoder\.grc/d' "$D/soniks-flowgraphs/satellites/CMakeLists.txt" ;;
esac
apt-get update
apt-get install -qy --no-install-recommends cmake g++ make
cmake -S "$D/soniks-flowgraphs" -B /tmp/sfg-build -DCMAKE_INSTALL_PREFIX=/usr
cmake --build /tmp/sfg-build -j"$(nproc)"
cmake --install /tmp/sfg-build
rm -rf /tmp/sfg-build /var/lib/apt/lists/*

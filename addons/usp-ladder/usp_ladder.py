import os, re, satellites
d = os.path.join(os.path.dirname(satellites.__file__), 'satyaml')
TX = ("  {b} FSK USP:\n    frequency: 0\n    modulation: FSK\n    baudrate: {b}\n"
      "    deviation: {dv}\n    framing: USP\n    data:\n    - *tlm\n")
HEAD = "name: {name}\nnorad: {norad}\ndata:\n  &tlm Telemetry:\n    unknown\ntransmitters:\n"
n = 0
for f in sorted(os.listdir(d)):
    p = os.path.join(d, f)
    if not f.endswith('.yml'):
        continue
    t = open(p, encoding='utf-8').read()
    if not re.search(r'^\s+framing:\s*USP\s*$', t, re.M | re.I):
        continue
    name = re.search(r'^name:\s*(.+?)\s*$', t, re.M).group(1)
    norad = re.search(r'^norad:\s*(\d+)', t, re.M).group(1)
    out = HEAD.format(name=name, norad=norad) + "".join(TX.format(b=b, dv=b // 4) for b in (1200, 2400, 4800, 9600))
    open(p, 'w', encoding='utf-8').write(out)
    n += 1
print(f"USP ladder written to {n} satyaml files in {d}")

#!/bin/sh
set -e
P=$(head -1 "$(command -v satnogs-client)" | cut -c3-)
PKG=$("$P" -c "import satnogsclient,os;print(os.path.dirname(satnogsclient.__file__))")
"$P" - "$PKG/observer/observer.py" <<'PY'
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
old = "        sample_rate = find_sample_rate(str(self.baud), self.get_script_name())\n"
new = ("        sample_rate = dispatcher_samp_rate(self.mode, self.baud)\n"
       "        source = 'dispatcher'\n"
       "        if sample_rate is None:\n"
       "            sample_rate = find_sample_rate(str(self.baud), self.get_script_name())\n"
       "            source = 'find_sample_rate'\n"
       "        LOGGER.info('Observation %s: mode %s, baud %s, NORAD %s, IQ %s sps (%s)',\n"
       "                    self.observation_id, self.mode, self.baud, self.norad_cat_id,\n"
       "                    sample_rate, source)\n")
helper = '''

def dispatcher_samp_rate(mode, baud):
    """IQ rate the flowgraph dispatcher streams to gr_satellites (as in SONIKS)."""
    args = ['flowgraph_dispatcher', f'--mode={mode}']
    try:
        if baud:
            args.append(f'--baud={int(float(baud))}')
        args.append('--print-out-samp-rate')
        done = subprocess.run(args, capture_output=True, text=True, timeout=30, check=False)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    lines = done.stdout.strip().splitlines()
    answer = lines[-1].strip() if lines else ''
    if done.returncode != 0 or not answer.isdigit():
        return None
    return int(answer)
'''
if s.count(old) != 1:
    sys.exit("observer.py: find_sample_rate line not found exactly once")
if "import subprocess" not in s:
    sys.exit("observer.py: subprocess not imported")
open(p, 'w', encoding='utf-8').write(s.replace(old, new) + helper)
PY
"$P" -c "import satnogsclient.observer.observer as o; print(o.dispatcher_samp_rate('BPSK', 9600))"

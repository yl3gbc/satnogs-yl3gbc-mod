#!/bin/sh
set -e
F=$(ls /opt/pipx/venvs/satnogs-client/lib/python3*/site-packages/satnogsclient/observer/observer.py)
python3 - "$F" <<'EOF'
import sys
p = sys.argv[1]
s = open(p).read()
old = "            int(self.norad_cat_id),\n"
new = "            grsat_norad(self.tle, self.norad_cat_id),\n"
assert s.count(old) == 1, "GrSat norad line not found"
s = s.replace(old, new)
s += '''

def grsat_norad(tle, norad_cat_id):
    """NORAD for gr_satellites: from TLE line 2 (as SONIKS), else from the job."""
    try:
        norad = int(tle['tle2'].split()[1])
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        norad = int(norad_cat_id)
    if norad != int(norad_cat_id):
        LOGGER.info('gr_satellites NORAD %s from TLE (job NORAD %s)', norad, norad_cat_id)
    return norad
'''
open(p, "w").write(s)
EOF

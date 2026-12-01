"""SSTV from the pass audio, as in SONIKS (decoders/sstv.py), in the background."""
import logging
from datetime import datetime, timezone
from os import path
from shlex import quote
from shutil import copyfile
from subprocess import DEVNULL, Popen
LOGGER = logging.getLogger(__name__)
SSTV_NORADS = frozenset({57172, 57187, 57189, 57190, 57203, 57180, 57182, 59112, 61762, 61772,
                         61765, 61766, 63427, 64890, 64891, 64892, 67279, 67287, 67290, 67291})
TIMEOUT = 600
def decode(obs_id, norad, ogg):
    if norad not in SSTV_NORADS or not ogg or not path.isfile(ogg):
        return
    work = f'/var/lib/satnogs-client/sstv_{obs_id}'
    ts = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%S')
    copyfile(ogg, f'{work}.ogg')
    cmd = (f'mkdir -p {work} && timeout {TIMEOUT} sstv -d {work}.ogg -o {work}/data_{obs_id}_{ts}_sstv.png; '
           f'mv {work}/data_*.png {quote(path.dirname(ogg))}/; rm -rf {work} {work}.ogg')
    Popen(['nice', '-n', '19', 'sh', '-c', cmd], stdout=DEVNULL, stderr=DEVNULL, start_new_session=True)
    LOGGER.info('SSTV %s: decoding %s in the background', obs_id, ogg)

"""METEOR-M LRPT after the pass, as in SONIKS (decision 213), in the background."""
import logging
from datetime import datetime, timezone
from glob import glob
from os import path
from shlex import quote
from subprocess import DEVNULL, Popen
LOGGER = logging.getLogger(__name__)
OWN_DUMP = '/var/lib/satnogs-client/lrpt.raw'
def decode(obs_id, baud, samp_rate, output_path, dump_prefix, own):
    dumps = sorted(glob(f'{dump_prefix}_cs16_*.raw'), key=path.getmtime)
    if not dumps:
        LOGGER.warning('LRPT %s: no IQ dump found for %s', obs_id, dump_prefix)
        return
    ts = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%S')
    tmp, image = f'/var/lib/satnogs-client/lrpt_{obs_id}.png', f'{output_path}/data_{obs_id}_{ts}.png'
    b = int(float(baud))
    cmd = (f'meteor_demod --batch --quiet -O 8 -f 128 -s {samp_rate} -r {b} -m oqpsk --bps 16 '
           f'--stdout {quote(dumps[-1])} | meteor_decode --batch {"--int " if b == 80000 else ""}'
           f'--diff -a 65,65,64 -o {quote(tmp)} - && mv {quote(tmp)} {quote(image)}')
    # own dump kept while LRPT is being diagnosed
    log = open(f'/var/lib/satnogs-client/lrpt_{obs_id}.log', 'w')
    Popen(['nice', '-n', '19', 'sh', '-c', cmd], stdout=log, stderr=log, start_new_session=True)
    LOGGER.info('LRPT %s: decoding %s in the background', obs_id, dumps[-1])

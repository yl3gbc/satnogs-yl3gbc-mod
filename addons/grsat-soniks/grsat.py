# Original source: https://github.com/kng/satnogs-client-docker/blob/main/addons/scripts/grsat.py
# Copyright 2024-2025 Daniel Ekman <knegge@gmail.com>
# Satellite selection as in the SONIKS client (decisions 135, 177, 203).
# License: AGPLv3
import logging
import signal
from base64 import b64encode
from datetime import datetime, timedelta
from glob import glob
from json import dump
from os import kill, makedirs, path, unlink
from shutil import copyfile
from struct import unpack
from subprocess import DEVNULL, Popen

from satnogsclient import settings

try:
    from imagedecode import ImageDecode
    HAS_IMAGEDECODE = True
except ImportError:
    HAS_IMAGEDECODE = False

LOGGER = logging.getLogger(__name__)

IMAGE_SATCFG = '/usr/local/bin/sat.cfg'


def ensure_satcfg(source=IMAGE_SATCFG):
    """Copy sat.cfg once, as in SONIKS: operator edits are not overwritten."""
    target = path.join(path.expanduser('~'), '.gr_satellites', 'sat.cfg')
    if path.exists(target) or not path.isfile(source):
        return
    try:
        makedirs(path.dirname(target), exist_ok=True)
        copyfile(source, target)
    except OSError as e:
        LOGGER.warning('Unable to copy sat.cfg to %s: %s', target, e)
    else:
        LOGGER.info('sat.cfg copied to %s', target)

SATYAML_DIR = '@SATYAML_DIR@'

USP_MODE = 'GMSK USP'
USP_NAME = 'USP 1200-9600'
USP_BAUDS = (1200, 2400, 4800, 9600)
GENERIC_FRAMINGS = {
    'FSK': ('FSK', 'AX.25 G3RUH'),
    'GFSK': ('FSK', 'AX.25 G3RUH'),
    'GMSK': ('FSK', 'AX.25 G3RUH'),
    'MSK': ('FSK', 'AX.25 G3RUH'),
    'BPSK': ('BPSK', 'AX.25 G3RUH'),
    'AFSK': ('AFSK', 'AX.25'),
}
GENERIC_DEVIATION_DIVISOR = {'FSK': 2, 'GFSK': 2, 'GMSK': 4, 'MSK': 4}
MODE_ARGS = {USP_MODE: ['--syncword_threshold', '20', '--clk_bw', '0.1']}
# Modes decoded by their own flowgraph: gr_satellites is not run (SONIKS decision 193).
GRAPH_MODES = ('LoRa', 'GFSK USLP', 'LRPT', 'GENESIS FSK', 'FSK QUBIK')

SATYAML_HEAD = 'name: {name}\nnorad: 0\ndata:\n  &tlm Telemetry:\n    unknown\ntransmitters:\n'
TRANSMITTER = ('  {tname}:\n    frequency: 0\n    modulation: {modulation}\n'
               '    baudrate: {baud}\n{extra}    framing: {framing}\n    data:\n    - *tlm\n')


def known_norads():
    norads = set()
    for yml in glob(f'{SATYAML_DIR}/*.yml'):
        with open(yml, encoding='utf-8') as f:
            for line in f:
                if line.startswith('norad:'):
                    try:
                        norads.add(int(line.split(':', 1)[1].strip()))
                    except ValueError:
                        pass
                    break
    return norads


def parse_baud(baud):
    try:
        value = int(float(baud))
    except (TypeError, ValueError):
        return None
    return value if value > 0 else None


def generic_satyaml(mode, baud):
    """Name and text of the generic satyaml for a mode, or None."""
    if mode == USP_MODE:
        text = SATYAML_HEAD.format(name=USP_NAME)
        for b in USP_BAUDS:
            text += TRANSMITTER.format(tname=f'{b} FSK USP', modulation='FSK', baud=b,
                                       extra=f'    deviation: {b // 4}\n', framing='USP')
        return USP_NAME, text
    baud = parse_baud(baud)
    if mode not in GENERIC_FRAMINGS or not baud:
        return None
    modulation, framing = GENERIC_FRAMINGS[mode]
    name = f'{modulation} {baud} {framing}'
    if modulation == 'AFSK':
        extra = '    af_carrier: 1700\n    deviation: 500\n'
    elif mode in GENERIC_DEVIATION_DIVISOR:
        extra = f'    deviation: {baud // GENERIC_DEVIATION_DIVISOR[mode]}\n'
    else:
        extra = ''
    return name, SATYAML_HEAD.format(name=name) + TRANSMITTER.format(
        tname=name, modulation=modulation, baud=baud, extra=extra, framing=framing)


def parse_kiss_file(infile):
    ts = datetime.now()
    for row in infile.read().split(b'\xC0'):
        if len(row) == 9 and row[0] == 9:
            ts = datetime(1970, 1, 1) + timedelta(seconds=unpack('>Q', row[1:])[0] / 1000)
        if len(row) > 0 and row[0] == 0:
            yield ts, row[1:].replace(b'\xdb\xdc', b'\xc0').replace(b'\xdb\xdd', b'\xdb')


def kiss_to_json(kiss_file, output_path, filename_template):
    with open(kiss_file, 'rb') as kf:
        LOGGER.info('Processing kiss file')
        num_frames = 0
        for ts, frame in parse_kiss_file(kf):
            if len(frame) == 0:
                continue
            datafile = f'{output_path}/{filename_template.format(timestamp=ts)}'
            ext = 0
            while path.isfile(f'{datafile}{ext}'):
                ext += 1
            datafile += str(ext)
            with open(datafile, 'w', encoding='utf-8') as df:
                dump({'decoder_name': 'gr-satellites', 'pdu': b64encode(frame).decode()},
                     df, default=str)
            num_frames += 1
        LOGGER.info('Total frames: %d', num_frames)


def find_decimation(baudrate, min_decimation=4, audio_samp_rate=48e3, multiple=2):
    while min_decimation * baudrate < audio_samp_rate:
        min_decimation = min_decimation + 1
    if min_decimation % multiple:
        min_decimation = min_decimation + multiple - min_decimation % multiple
    return min_decimation


def find_sample_rate(baudrate, script='', sps=4, audio_samp_rate=48000):
    # pylint: disable=too-many-return-statements
    try:
        baudrate = int(float(baudrate))
    except ValueError:
        baudrate = 9600
    if baudrate < 1:
        baudrate = 9600
    if '_bpsk' in script:
        return find_decimation(baudrate, 2, audio_samp_rate, sps) * baudrate
    if '_fsk' in script:
        return max(4, find_decimation(baudrate, 2, audio_samp_rate)) * baudrate
    if '_sstv' in script:
        return 4 * 4160 * 4
    if '_qubik' in script:
        return max(4, find_decimation(baudrate, 2, audio_samp_rate)) * baudrate
    if '_apt' in script:
        return 4 * 4160 * 4
    if '_ssb' in script:
        return find_decimation(baudrate, 2, audio_samp_rate, sps) * baudrate
    return audio_samp_rate


class GrSat:

    def __init__(self, obs_id, norad_cat_id, start_time, sample_rate, mode=None, baud=None):
        self.obs_id = obs_id
        self.norad_cat_id = norad_cat_id
        self.start_time = start_time
        self.sample_rate = sample_rate
        self.mode = (mode or '').strip()
        self.baud = baud
        self.kiss_file = f'{settings.SATNOGS_APP_PATH}/grsat_{self.obs_id}.kiss'
        self.log_file = f'{settings.SATNOGS_APP_PATH}/grsat_{self.obs_id}.log'
        self.pid_file = f'{settings.SATNOGS_APP_PATH}/grsat_{settings.SATNOGS_STATION_ID}.pid'
        self.satyaml_file = None

    def _satellite(self):
        generic = None
        if self.mode == USP_MODE or self.norad_cat_id not in known_norads():
            generic = generic_satyaml(self.mode, self.baud)
        if generic is None:
            return str(self.norad_cat_id), f'NORAD {self.norad_cat_id}'
        name, text = generic
        self.satyaml_file = f'{settings.SATNOGS_APP_PATH}/grsat_{self.obs_id}.yml'
        with open(self.satyaml_file, 'w', encoding='utf-8') as f:
            f.write(text)
        return self.satyaml_file, f'generic satyaml {name}'

    def start_gr_satellites(self):
        if self.mode in GRAPH_MODES:
            LOGGER.info('gr_satellites not started for observation %d: mode %s has its own decoder',
                        self.obs_id, self.mode)
            return
        ensure_satcfg()
        satellite, label = self._satellite()
        mode_args = MODE_ARGS.get(self.mode, [])
        LOGGER.info('Starting gr_satellites for observation %d at %d sps: %s %s', self.obs_id,
                    self.sample_rate, label, ' '.join(mode_args))
        gr_app = [
            settings.GR_SATELLITES_APP, satellite,
            '--samp_rate', str(self.sample_rate),
            '--iq', '--udp', '--udp_raw',
            '--udp_port', str(settings.UDP_DUMP_PORT),
            '--kiss_out', self.kiss_file,
            '--ignore_unknown_args',
            '--satcfg',
            *mode_args,
        ]
        if 0 < settings.GR_SATELLITES_ZMQ_PORT <= 65535:
            gr_app.extend(['--zmq_pub', f'tcp://0.0.0.0:{settings.GR_SATELLITES_ZMQ_PORT}'])
        LOGGER.debug(' '.join(gr_app))
        try:
            if settings.GR_SATELLITES_KEEPLOGS:
                logfile = open(self.log_file, 'w', encoding='utf-8')
            else:
                logfile = DEVNULL
            s = Popen(gr_app, stdout=logfile, stderr=logfile)
            with open(self.pid_file, 'w', encoding='utf-8') as pf:
                pf.write(str(s.pid))
        except (FileNotFoundError, TypeError, OSError) as e:
            LOGGER.warning('Unable to launch %s: %s', settings.GR_SATELLITES_APP, str(e))

    def stop_gr_satellites(self):
        try:
            with open(self.pid_file, 'r', encoding='utf-8') as pf:
                kill(int(pf.readline()), signal.SIGKILL)
            unlink(self.pid_file)
            LOGGER.info('Stopped gr_satellites')
        except (FileNotFoundError, ProcessLookupError, OSError):
            LOGGER.info('No gr_satellites running')
        if path.isfile(self.kiss_file):
            filename_template = f'data_{self.obs_id}_{{timestamp:%Y-%m-%dT%H-%M-%S}}_g'
            kiss_to_json(self.kiss_file, settings.SATNOGS_OUTPUT_PATH, filename_template)
            if HAS_IMAGEDECODE:
                ImageDecode(self.kiss_file, self.norad_cat_id,
                            f'{settings.SATNOGS_OUTPUT_PATH}/data_{self.obs_id}_')
            if not settings.GR_SATELLITES_KEEPLOGS or path.getsize(self.kiss_file) == 0:
                unlink(self.kiss_file)
        if self.satyaml_file and path.isfile(self.satyaml_file):
            unlink(self.satyaml_file)
        if path.isfile(self.log_file) and (not settings.GR_SATELLITES_KEEPLOGS
                                           or path.getsize(self.log_file) == 0):
            unlink(self.log_file)

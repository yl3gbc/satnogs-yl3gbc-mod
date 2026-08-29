import logging
import threading
import time
from datetime import datetime

import Hamlib
import pytz
from satnogs_predict import get_doppler_adjusted_frequency

from satnogsclient import settings
from satnogsclient.observer.orbital import find_observation_pass_midpoint, pinpoint
from satnogsclient.rig import Rig
from satnogsclient.rotator import Rotator

LOGGER = logging.getLogger(__name__)


class Worker(object):
    """Class to facilitate as a worker for rotctl/rigctl."""
    # sleep time of loop (in seconds)
    _sleep_time = 0.1

    # loop flag
    _stay_alive = False

    # end when this timestamp is reached
    _observation_end = None

    observer = None
    satellite = None

    def __init__(self, time_to_stop=None, sleep_time=None):
        """Initialize worker class."""
        if time_to_stop:
            self._observation_end = time_to_stop
        if sleep_time:
            self._sleep_time = sleep_time
        self.track = None

    @property
    def is_alive(self):
        """Returns if tracking loop is alive or not."""
        return self._stay_alive

    @is_alive.setter
    def is_alive(self, value):
        """Sets value if tracking loop is alive or not."""
        self._stay_alive = value

    def trackobject(self, observer, satellite):
        """Sets tracking object.
        Can also be called while tracking to manipulate observation.

        :param observer: satnogs-predict Observer for the observation point.
        :type observer: satnogs_predict.Observer
        :param satellite: satnogs-predict Satellite to track.
        :type satellite: satnogs_predict.Satellite
        """
        self.observer = observer
        self.satellite = satellite

    def trackstart(self):
        """Starts the thread that communicates tracking info to remote socket.
        Stops by calling trackstop()
        """
        self.is_alive = True
        LOGGER.debug('Tracking initiated')
        if not all([self.observer, self.satellite]):
            raise ValueError('Satellite or observer not defined.')

        self.track = threading.Thread(target=self._communicate_tracking_info)
        self.track.daemon = True
        self.track.start()

        return self.is_alive

    def send_to_socket(self, pin, sock):
        # Needs to be implemented in freq/track workers implicitly
        raise NotImplementedError

    def _communicate_tracking_info(self):
        raise NotImplementedError

    def trackstop(self):
        """Sets object flag to false and stops the tracking thread."""
        self.is_alive = False
        self.track.join()
        LOGGER.debug('Tracking stopped.')


class WorkerTrack(Worker):
    _azimuth = None
    _altitude = None

    _midpoint = None
    _flip = False

    def __init__(self, port, **kwargs):
        """Initialize WorkerTrack class.

        :param port: Serial port for Hamlib-controlled rotator OR the network address
                     of a rotctld instance (e.g. 'localhost:4533')
        :param *kwargs: Keyword arguments of parent class Worker
        """
        self._port = port

        super().__init__(**kwargs)

    def _communicate_tracking_info(self):
        """Runs as a daemon thread, communicating tracking info to remote socket.
        Uses observer and satellite objects set by trackobject().
        Will exit when observation_end timestamp is reached.
        """
        rotator = Rotator(settings.SATNOGS_ROT_MODEL, settings.SATNOGS_ROT_BAUD,
                          settings.SATNOGS_ROT_PORT)
        rotator.open()

        # track satellite
        while self.is_alive:

            pin = pinpoint(self.observer, self.satellite)
            if pin['ok']:
                self.send_to_socket(pin, rotator)
                time.sleep(self._sleep_time)

        rotator.close()

    @staticmethod
    def find_midpoint(observer, satellite, end):
        return find_observation_pass_midpoint(observer, satellite, end)

    @staticmethod
    def normalize_angle(num, lower=0, upper=360):
        res = num
        if num > upper or num == lower:
            num = lower + abs(num + upper) % (abs(lower) + abs(upper))
        if num < lower or num == upper:
            num = upper - abs(num - lower) % (abs(lower) + abs(upper))
        res = lower if num == upper else num
        return res

    @staticmethod
    def flip_coordinates(azi, alt, timestamp, midpoint):
        midpoint_azi, midpoint_alt, midpoint_timestamp = midpoint
        if timestamp >= midpoint_timestamp:
            azi = midpoint_azi + (midpoint_azi - azi)
            alt = midpoint_alt + (midpoint_alt - alt)
            return (WorkerTrack.normalize_angle(azi), WorkerTrack.normalize_angle(alt))
        return (azi, alt)

    def trackobject(self, *args):
        """Track object

        :param args: Positional Arguments of parent class Worker
        """
        super().trackobject(*args)

        if settings.SATNOGS_ROT_FLIP and settings.SATNOGS_ROT_FLIP_ANGLE:
            if not self._observation_end:
                LOGGER.warning('Could not calculate antenna midpoint without observation end.')
                self._flip = False
                return

            self._midpoint = WorkerTrack.find_midpoint(self.observer, self.satellite,
                                                       self._observation_end)
            if self._midpoint:
                LOGGER.debug('Antenna midpoint: AZ%.2f EL%.2f %s', *self._midpoint)
                self._flip = self._midpoint[1] >= settings.SATNOGS_ROT_FLIP_ANGLE
                LOGGER.info('Antenna flip: %s', self._flip)
            else:
                LOGGER.warning('Could not calculate antenna midpoint for rotator flip.')
                self._flip = False

    def send_to_socket(self, pin, sock):
        # Read az/alt of sat in degrees
        azi = pin['az']
        alt = pin['alt']
        if self._flip:
            azi, alt = WorkerTrack.flip_coordinates(azi, alt, datetime.now(pytz.utc),
                                                    self._midpoint)
        self._azimuth = azi
        self._altitude = alt
        # read current position of rotator in degrees
        (cur_azi, cur_alt) = sock.position
        LOGGER.debug('Rotator position: current AZ%.2f EL%.2f, target AZ%.2f EL%.2f', cur_azi,
                     cur_alt, azi, alt)
        # if the need to move exceeds threshold, then do it
        # Take the 360 modulus of the azimuth position, to handle rotators that report
        # positions in overwind regions as values outside the range 0-360.
        if (abs(azi - cur_azi % 360.0) > settings.SATNOGS_ROT_THRESHOLD
                or abs(alt - cur_alt) > settings.SATNOGS_ROT_THRESHOLD):
            msg = (azi, alt)
            LOGGER.debug('Rotctld msg: %s', msg)
            sock.position = msg


class WorkerFreq(Worker):
    # frequency of original signal
    _frequency = None

    def __init__(self, ip, port, **kwargs):
        """Initialize WorkerFreq class.

        :param ip: Hamlib rigctld ip
        :param port: Hamlib rigctld port
        :param *kwargs: Keyword arguments of parent class Worker
        """
        self._ip = ip
        self._port = port

        super().__init__(**kwargs)

    def _communicate_tracking_info(self):
        """Runs as a daemon thread, communicating tracking info to remote socket.
        Uses observer and satellite objects set by trackobject().
        Will exit when observation_end timestamp is reached.
        """
        rig = Rig(Hamlib.RIG_MODEL_NETRIGCTL, '{}:{}'.format(self._ip, self._port))
        rig.open()

        # track satellite
        while self.is_alive:

            pin = pinpoint(self.observer, self.satellite)
            if pin['ok']:
                self.send_to_socket(pin, rig)
                time.sleep(self._sleep_time)

        rig.close()

    def trackobject(self, frequency, observer, satellite):
        """Track object

        :param frequency: Frequency of original signal in Hz
        :type frequency: int
        :param observer: satnogs-predict Observer for the observation point.
        :type observer: satnogs_predict.Observer
        :param satellite: satnogs-predict Satellite to track.
        :type satellite: satnogs_predict.Satellite
        """
        self._frequency = frequency

        super().trackobject(observer, satellite)

    def send_to_socket(self, pin, sock):
        doppler_calc_freq = get_doppler_adjusted_frequency(pin['rng_vlct'], self._frequency)
        msg = int(doppler_calc_freq)
        LOGGER.debug('Initial frequency: %s', self._frequency)
        LOGGER.debug('Rigctld msg: %s', msg)
        sock.frequency = msg

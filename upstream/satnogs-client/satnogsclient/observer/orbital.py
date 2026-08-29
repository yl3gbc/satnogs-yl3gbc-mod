import logging
from datetime import datetime

import pytz
from satnogs_predict import Instant
from satnogs_predict import Observer as PredictObserver
from satnogs_predict import RangeToPassError, Satellite, TimeRange, get_altaz, \
    get_and_validate_pass_from_range, get_range

LOGGER = logging.getLogger(__name__)


def satellite_from_dict(satellite_dict):
    return Satellite.from_tle(
        line0=str(satellite_dict['tle0']),
        line1=str(satellite_dict['tle1']),
        line2=str(satellite_dict['tle2']),
    )


def observer_from_dict(station_location_dict):
    return PredictObserver(
        lat_deg=float(station_location_dict['lat']),
        lon_deg=float(station_location_dict['lon']),
        elevation_meters=float(station_location_dict['elev']),
        horizon_deg=0.0,
    )


def _ensure_utc_datetime(timestamp):
    if timestamp.tzinfo is None:
        return pytz.utc.localize(timestamp)
    return timestamp.astimezone(pytz.utc)


def pinpoint(observer, satellite, timestamp=None):
    """Provides azimuth and altitude of tracked object.

    args:
        observer: satnogs-predict Observer for the observation point.
        satellite: satnogs-predict Satellite to track.
        time: timestamp we want to use for pinpointing the observed object.

        returns:
            Dictionary containing azimuth, altitude, range, range velocity and "ok".
    """
    # time of observation
    if not timestamp:
        timestamp = datetime.now(pytz.utc)
    timestamp = _ensure_utc_datetime(timestamp)

    # observation calculation
    try:
        instant = Instant.from_datetime(timestamp)
        altaz_sample = get_altaz(satellite, observer, instant)
        range_sample = get_range(satellite, observer, instant)
    except (TypeError, ValueError):
        LOGGER.error('Something went wrong calculating satellite data.', exc_info=True)
        return {'ok': False}
    calculated_data = {
        'alt': altaz_sample.altitude_deg,
        'az': altaz_sample.azimuth_deg,
        'rng': range_sample.range_m,
        'rng_vlct': range_sample.range_rate,
        'ok': True
    }

    LOGGER.debug('Calculated data: %s', calculated_data)
    return calculated_data


def find_observation_pass_midpoint(observer, satellite, end):
    """Return the azimuth, altitude and timestamp for the observation pass maximum."""
    start = datetime.now(pytz.utc)
    end = _ensure_utc_datetime(end)

    observation_range = TimeRange.from_datetimes(start, end)
    try:
        observation_pass = get_and_validate_pass_from_range(
            satellite=satellite,
            observer=observer,
            time_range=observation_range,
        )
    except (RangeToPassError, ValueError):
        LOGGER.warning('Could not match observation range to a single satellite pass.',
                       exc_info=True)
        return None

    max_altitude_sample = observation_pass.max_altitude_sample
    return (
        max_altitude_sample.azimuth_deg,
        max_altitude_sample.altitude_deg,
        max_altitude_sample.instant.to_datetime(),
    )

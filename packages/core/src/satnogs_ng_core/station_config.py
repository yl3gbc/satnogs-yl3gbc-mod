from __future__ import annotations

import ipaddress
import math
import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from .station_env import StationEnvironmentError, load_env

_REQUIRED = ("SATNOGS_API_TOKEN", "SATNOGS_ARTIFACTS_API_TOKEN", "SATNOGS_STATION_ELEV", "SATNOGS_STATION_ID", "SATNOGS_STATION_LAT", "SATNOGS_STATION_LON", "SATNOGS_ARTIFACTS_ENABLED", "SATNOGS_SOAPY_RX_DEVICE", "SATNOGS_ANTENNA", "SATNOGS_LOG_LEVEL", "SATNOGS_RX_SAMP_RATE", "SATNOGS_RF_GAIN", "SATNOGS_PPM_ERROR", "GR_SATELLITES_ENABLED", "GR_SATELLITES_APP", "GR_SATELLITES_KEEPLOGS", "UDP_DUMP_HOST")
_SUPPORTED = _REQUIRED
_RECEIVER_REQUIRED = (
    "SATNOGS_SOAPY_RX_DEVICE",
    "SATNOGS_ANTENNA",
    "SATNOGS_RX_SAMP_RATE",
    "SATNOGS_RF_GAIN",
    "SATNOGS_PPM_ERROR",
)

def _number(name: str, value: str) -> float:
    try: result = float(value)
    except ValueError as error: raise StationEnvironmentError(f"{name} must be numeric") from error
    if not math.isfinite(result): raise StationEnvironmentError(f"{name} must be finite")
    return result

def _boolean(name: str, value: str) -> bool:
    normalized = value.casefold()
    if normalized in {"1", "true", "yes", "on"}: return True
    if normalized in {"0", "false", "no", "off"}: return False
    raise StationEnvironmentError(f"{name} must be boolean")


@dataclass(frozen=True, slots=True)
class StationConfig:
    api_token: str = field(repr=False)
    artifacts_api_token: str = field(repr=False)
    station_elev: float
    station_id: int
    station_lat: float
    station_lon: float
    artifacts_enabled: bool
    soapy_rx_device: str
    antenna: str
    log_level: str
    rx_sample_rate: float
    rf_gain: float
    ppm_error: float
    gr_satellites_enabled: bool
    gr_satellites_app: str
    gr_satellites_keep_logs: bool
    udp_dump_host: str

    @classmethod
    def from_values(cls, values: Mapping[str, str]) -> "StationConfig":
        missing = tuple(key for key in _REQUIRED if not values.get(key))
        if missing:
            raise StationEnvironmentError(f"missing required ENV variables: {', '.join(missing)}")
        try:
            station_id = int(values["SATNOGS_STATION_ID"])
        except ValueError as error:
            raise StationEnvironmentError("SATNOGS_STATION_ID must be an integer") from error
        elevation = _number("SATNOGS_STATION_ELEV", values["SATNOGS_STATION_ELEV"])
        latitude = _number("SATNOGS_STATION_LAT", values["SATNOGS_STATION_LAT"])
        longitude = _number("SATNOGS_STATION_LON", values["SATNOGS_STATION_LON"])
        sample_rate = _number("SATNOGS_RX_SAMP_RATE", values["SATNOGS_RX_SAMP_RATE"])
        gain = _number("SATNOGS_RF_GAIN", values["SATNOGS_RF_GAIN"])
        ppm = _number("SATNOGS_PPM_ERROR", values["SATNOGS_PPM_ERROR"])
        if station_id <= 0 or not -90 <= latitude <= 90 or not -180 <= longitude <= 180 or sample_rate <= 0:
            raise StationEnvironmentError("invalid station identity, coordinates, or sample rate")
        try:
            ipaddress.ip_address(values["UDP_DUMP_HOST"])
        except ValueError as error:
            raise StationEnvironmentError("UDP_DUMP_HOST must be an IP address") from error
        return cls(values["SATNOGS_API_TOKEN"], values["SATNOGS_ARTIFACTS_API_TOKEN"], elevation, station_id, latitude, longitude, _boolean("SATNOGS_ARTIFACTS_ENABLED", values["SATNOGS_ARTIFACTS_ENABLED"]), values["SATNOGS_SOAPY_RX_DEVICE"], values["SATNOGS_ANTENNA"], values["SATNOGS_LOG_LEVEL"], sample_rate, gain, ppm, _boolean("GR_SATELLITES_ENABLED", values["GR_SATELLITES_ENABLED"]), values["GR_SATELLITES_APP"], _boolean("GR_SATELLITES_KEEPLOGS", values["GR_SATELLITES_KEEPLOGS"]), values["UDP_DUMP_HOST"])

    @classmethod
    def from_files(cls, path: Path, receiver_path: Path | None = None, environ: Mapping[str, str] | None = None) -> "StationConfig":
        values = dict(load_env(path))
        if receiver_path is not None:
            receiver = dict(load_env(receiver_path))
            unsupported = tuple(key for key in receiver if key not in _RECEIVER_REQUIRED)
            if unsupported:
                raise StationEnvironmentError(f"unsupported receiver ENV variables: {', '.join(unsupported)}")
            missing = tuple(key for key in _RECEIVER_REQUIRED if key not in receiver)
            if missing:
                raise StationEnvironmentError(f"missing receiver ENV variables: {', '.join(missing)}")
            values.update(receiver)
        active = os.environ if environ is None else environ
        for key in _SUPPORTED:
            if key in active:
                if not active[key]:
                    raise StationEnvironmentError(f"active process ENV value must not be empty: {key}")
                values[key] = active[key]
        return cls.from_values(values)

    @classmethod
    def from_file(cls, path: Path, environ: Mapping[str, str] | None = None) -> "StationConfig":
        return cls.from_files(path, None, environ)

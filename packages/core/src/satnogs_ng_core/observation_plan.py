from __future__ import annotations

from dataclasses import dataclass

from satnogs_ng_addon_sdk import ReceiverRequest

from .observation_job import ObservationJob
from .station_config import StationConfig

class ObservationPlanError(ValueError):
    pass

@dataclass(frozen=True, slots=True)
class ObservationReceiverPlan:
    job: ObservationJob
    soapy_device: str
    request: ReceiverRequest

    @classmethod
    def from_station(cls, job: ObservationJob, config: StationConfig) -> "ObservationReceiverPlan":
        if not config.rx_sample_rate.is_integer():
            raise ObservationPlanError("receiver sample rate must be a whole number of hertz")
        request = ReceiverRequest(center_frequency_hz=job.frequency, sample_rate_hz=int(config.rx_sample_rate), gain_db=config.rf_gain, frequency_correction_ppm=config.ppm_error, antenna=config.antenna)
        return cls(job, config.soapy_rx_device, request)

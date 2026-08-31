from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from .decoder_plan import StandardDecoderPlan
from .observation_job import ObservationJob
from .observation_plan import ObservationReceiverPlan
from .station_config import StationConfig

@dataclass(frozen=True, slots=True)
class StandardFlowgraphPlan:
    receiver: ObservationReceiverPlan
    decoder: StandardDecoderPlan

    @classmethod
    def from_station(cls, job: ObservationJob, config: StationConfig) -> "StandardFlowgraphPlan":
        return cls(ObservationReceiverPlan.from_station(job, config), StandardDecoderPlan.from_job(job))

    def to_mapping(self) -> Mapping[str, object]:
        job = self.receiver.job
        request = self.receiver.request
        return MappingProxyType({"observation_id": job.id, "start": job.start.isoformat(), "end": job.end.isoformat(), "norad_cat_id": job.norad_cat_id, "tle": job.tle, "soapy_device": self.receiver.soapy_device, "center_frequency_hz": request.center_frequency_hz, "sample_rate_hz": request.sample_rate_hz, "bandwidth_hz": request.bandwidth_hz, "gain_db": request.gain_db, "frequency_correction_ppm": request.frequency_correction_ppm, "antenna": request.antenna, "requested_mode": job.mode, "selected_mode": self.decoder.selected_mode, "flowgraph": self.decoder.flowgraph, "framing": self.decoder.framing, "baud": job.baud, "fallback": self.decoder.fallback})

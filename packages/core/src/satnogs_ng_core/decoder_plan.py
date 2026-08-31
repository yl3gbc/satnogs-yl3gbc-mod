from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType

from .observation_job import ObservationJob

_DEFAULT_MODE = "FM"
_MODES = MappingProxyType({"AFSK": ("AFSK1K2", None), "APT": ("APT", None), "BPSK": ("BPSK", "ax25"), "BPSK PMT-A3": ("ARGOS_BPSK_PMT_A3", None), "CW": ("CW", None), "DUV": ("AMSAT_DUV", None), "FM": ("FM", None), "FSK": ("FSK", "ax25"), "FSK AX.100 Mode 5": ("FSK", "ax100_mode5"), "FSK AX.100 Mode 6": ("FSK", "ax100_mode6"), "GFSK": ("FSK", "ax25"), "GFSK Rktr": ("GFSK_RKTR", None), "GFSK/BPSK": ("GFSK/BPSK", None), "GMSK": ("FSK", "ax25"), "MSK": ("FSK", "ax25"), "MSK AX.100 Mode 5": ("FSK", "ax100_mode5"), "MSK AX.100 Mode 6": ("FSK", "ax100_mode6"), "SSTV": ("SSTV", None)})

@dataclass(frozen=True, slots=True)
class StandardDecoderPlan:
    job: ObservationJob
    selected_mode: str
    flowgraph: str
    framing: str | None
    fallback: bool

    @classmethod
    def from_job(cls, job: ObservationJob) -> "StandardDecoderPlan":
        selected = job.mode if job.mode in _MODES else _DEFAULT_MODE
        flowgraph, framing = _MODES[selected]
        return cls(job, selected, flowgraph, framing, selected != job.mode)

def supported_decoder_modes() -> tuple[str, ...]:
    return tuple(_MODES)

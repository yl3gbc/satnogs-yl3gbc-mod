"""Constants for SSTV specification and each supported mode"""

from enum import Enum
from dataclasses import dataclass, field
from typing import List

class COL_FMT(Enum):
    RGB = 1
    GBR = 2
    YUV = 3
    BW = 4

@dataclass
class SSTVMode:
    NAME: str
    COLOR: COL_FMT
    LINE_WIDTH: int
    LINE_COUNT: int
    SCAN_TIME: float
    SYNC_PULSE: float
    SYNC_PORCH: float
    SEP_PULSE: float
    CHAN_COUNT: int
    CHAN_SYNC: int
    CHAN_OFFSETS: List[float]
    LINE_TIME: float
    PIXEL_TIME: float
    HAS_START_SYNC: bool = False
    HAS_HALF_SCAN: bool = False
    HAS_ALT_SCAN: bool = False
    HALF_SCAN_TIME: float = 0.0
    HALF_PIXEL_TIME: float = 0.0
    SEP_PORCH: float = 0.0

# --- Martin 1 ---
_m1_sync = 0.004862
_m1_porch = 0.000572
_m1_sep = 0.000572
_m1_scan = 0.146432
_m1_chan_time = _m1_sep + _m1_scan
_m1_offsets = [_m1_sync + _m1_porch]
_m1_offsets.append(_m1_offsets[0] + _m1_chan_time)
_m1_offsets.append(_m1_offsets[1] + _m1_chan_time)

M1 = SSTVMode(
    NAME="Martin 1", COLOR=COL_FMT.GBR, LINE_WIDTH=320, LINE_COUNT=256,
    SCAN_TIME=_m1_scan, SYNC_PULSE=_m1_sync, SYNC_PORCH=_m1_porch, SEP_PULSE=_m1_sep,
    CHAN_COUNT=3, CHAN_SYNC=0, CHAN_OFFSETS=_m1_offsets,
    LINE_TIME=_m1_sync + _m1_porch + 3 * _m1_chan_time,
    PIXEL_TIME=_m1_scan / 320
)

# --- Martin 2 ---
_m2_scan = 0.073216
_m2_chan_time = _m1_sep + _m2_scan
_m2_offsets = [_m1_sync + _m1_porch]
_m2_offsets.append(_m2_offsets[0] + _m2_chan_time)
_m2_offsets.append(_m2_offsets[1] + _m2_chan_time)

M2 = SSTVMode(
    NAME="Martin 2", COLOR=COL_FMT.GBR, LINE_WIDTH=320, LINE_COUNT=256,
    SCAN_TIME=_m2_scan, SYNC_PULSE=_m1_sync, SYNC_PORCH=_m1_porch, SEP_PULSE=_m1_sep,
    CHAN_COUNT=3, CHAN_SYNC=0, CHAN_OFFSETS=_m2_offsets,
    LINE_TIME=_m1_sync + _m1_porch + 3 * _m2_chan_time,
    PIXEL_TIME=_m2_scan / 320
)

# --- Scottie 1 ---
_s1_sync = 0.009000
_s1_porch = 0.001500
_s1_sep = 0.001500
_s1_scan = 0.138240
_s1_chan_time = _s1_sep + _s1_scan
_s1_offsets = [_s1_sync + _s1_porch + _s1_chan_time]
_s1_offsets.append(_s1_offsets[0] + _s1_chan_time)
_s1_offsets.append(_s1_sync + _s1_porch)

S1 = SSTVMode(
    NAME="Scottie 1", COLOR=COL_FMT.GBR, LINE_WIDTH=320, LINE_COUNT=256,
    SCAN_TIME=_s1_scan, SYNC_PULSE=_s1_sync, SYNC_PORCH=_s1_porch, SEP_PULSE=_s1_sep,
    CHAN_COUNT=3, CHAN_SYNC=2, CHAN_OFFSETS=_s1_offsets,
    LINE_TIME=_s1_sync + 3 * _s1_chan_time,
    PIXEL_TIME=_s1_scan / 320,
    HAS_START_SYNC=True
)

# --- Scottie 2 ---
_s2_scan = 0.088064
_s2_chan_time = _s1_sep + _s2_scan
_s2_offsets = [_s1_sync + _s1_porch + _s2_chan_time]
_s2_offsets.append(_s2_offsets[0] + _s2_chan_time)
_s2_offsets.append(_s1_sync + _s1_porch)

S2 = SSTVMode(
    NAME="Scottie 2", COLOR=COL_FMT.GBR, LINE_WIDTH=320, LINE_COUNT=256,
    SCAN_TIME=_s2_scan, SYNC_PULSE=_s1_sync, SYNC_PORCH=_s1_porch, SEP_PULSE=_s1_sep,
    CHAN_COUNT=3, CHAN_SYNC=2, CHAN_OFFSETS=_s2_offsets,
    LINE_TIME=_s1_sync + 3 * _s2_chan_time,
    PIXEL_TIME=_s2_scan / 320,
    HAS_START_SYNC=True
)

# --- Scottie DX ---
_sdx_scan = 0.345600
_sdx_chan_time = _s1_sep + _sdx_scan
_sdx_offsets = [_s1_sync + _s1_porch + _sdx_chan_time]
_sdx_offsets.append(_sdx_offsets[0] + _sdx_chan_time)
_sdx_offsets.append(_s1_sync + _s1_porch)

SDX = SSTVMode(
    NAME="Scottie DX", COLOR=COL_FMT.GBR, LINE_WIDTH=320, LINE_COUNT=256,
    SCAN_TIME=_sdx_scan, SYNC_PULSE=_s1_sync, SYNC_PORCH=_s1_porch, SEP_PULSE=_s1_sep,
    CHAN_COUNT=3, CHAN_SYNC=2, CHAN_OFFSETS=_sdx_offsets,
    LINE_TIME=_s1_sync + 3 * _sdx_chan_time,
    PIXEL_TIME=_sdx_scan / 320,
    HAS_START_SYNC=True
)

# --- Robot 36 ---
_r36_sync = 0.009000
_r36_porch = 0.003000
_r36_sep = 0.004500
_r36_sep_porch = 0.001500
_r36_scan = 0.088000
_r36_half_scan = 0.044000
_r36_chan_time = _r36_sep + _r36_scan
_r36_offsets = [_r36_sync + _r36_porch]
_r36_offsets.append(_r36_offsets[0] + _r36_chan_time + _r36_sep_porch)

R36 = SSTVMode(
    NAME="Robot 36", COLOR=COL_FMT.YUV, LINE_WIDTH=320, LINE_COUNT=240,
    SCAN_TIME=_r36_scan, SYNC_PULSE=_r36_sync, SYNC_PORCH=_r36_porch, SEP_PULSE=_r36_sep,
    CHAN_COUNT=2, CHAN_SYNC=0, CHAN_OFFSETS=_r36_offsets,
    LINE_TIME=_r36_offsets[1] + _r36_half_scan,
    PIXEL_TIME=_r36_scan / 320,
    HAS_HALF_SCAN=True, HAS_ALT_SCAN=True,
    HALF_SCAN_TIME=_r36_half_scan, HALF_PIXEL_TIME=_r36_half_scan / 320,
    SEP_PORCH=_r36_sep_porch
)

# --- Robot 72 ---
_r72_scan = 0.138000
_r72_half_scan = 0.069000
_r72_chan_time = _r36_sep + _r72_scan
_r72_half_chan_time = _r36_sep + _r72_half_scan
_r72_offsets = [_r36_sync + _r36_porch]
_r72_offsets.append(_r72_offsets[0] + _r72_chan_time + _r36_sep_porch)
_r72_offsets.append(_r72_offsets[1] + _r72_half_chan_time + _r36_sep_porch)

R72 = SSTVMode(
    NAME="Robot 72", COLOR=COL_FMT.YUV, LINE_WIDTH=320, LINE_COUNT=240,
    SCAN_TIME=_r72_scan, SYNC_PULSE=_r36_sync, SYNC_PORCH=_r36_porch, SEP_PULSE=_r36_sep,
    CHAN_COUNT=3, CHAN_SYNC=0, CHAN_OFFSETS=_r72_offsets,
    LINE_TIME=_r72_offsets[2] + _r72_half_scan,
    PIXEL_TIME=_r72_scan / 320,
    HAS_HALF_SCAN=True, HAS_ALT_SCAN=False,
    HALF_SCAN_TIME=_r72_half_scan, HALF_PIXEL_TIME=_r72_half_scan / 320,
    SEP_PORCH=_r36_sep_porch
)

VIS_MAP = {
    8: R36,
    12: R72,
    40: M2,
    44: M1,
    56: S2,
    60: S1,
    76: SDX
}

BREAK_OFFSET = 0.300
LEADER_OFFSET = 0.010 + BREAK_OFFSET
VIS_START_OFFSET = 0.300 + LEADER_OFFSET

HDR_SIZE = 0.030 + VIS_START_OFFSET
HDR_WINDOW_SIZE = 0.010

VIS_BIT_SIZE = 0.030

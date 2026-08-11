#!/opt/pipx/venvs/satnogs-client/bin/python

import fcntl
import json
import os
import re
import sys
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path

warnings.filterwarnings(
    "ignore",
    message="Unable to import Axes3D.*",
)

import numpy as np
from satnogsclient.waterfall import Waterfall


def message(text):
    print(text, flush=True)


def parse_baud(value):
    if not value:
        return 0.0

    match = re.search(r"[0-9]+(?:\.[0-9]+)?", value)

    if not match:
        return 0.0

    return float(match.group(0))


def parse_tle_metadata(value):
    try:
        tle = json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return "UNKNOWN", "UNKNOWN"

    tle0 = str(tle.get("tle0", "")).strip()
    tle2 = str(tle.get("tle2", "")).strip()

    satellite = re.sub(r"^0\s+", "", tle0).strip()
    norad_match = re.match(r"^2\s+([0-9]+)", tle2)

    norad = (
        norad_match.group(1)
        if norad_match
        else "UNKNOWN"
    )

    return norad, satellite or "UNKNOWN"


def parse_observation_time(value):
    text = str(value or "").strip()

    for date_format in (
        "%Y-%m-%dT%H-%M-%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%SZ",
    ):
        try:
            parsed = datetime.strptime(text, date_format)
        except ValueError:
            continue

        return parsed.replace(tzinfo=timezone.utc)

    try:
        parsed = datetime.fromisoformat(
            text.replace("Z", "+00:00")
        )
    except ValueError:
        return datetime.now(timezone.utc)

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)

    return parsed.astimezone(timezone.utc)


def sanitize_log_value(value):
    return (
        str(value)
        .replace("|", "/")
        .replace("\r", " ")
        .replace("\n", " ")
        .strip()
    )


def count_decoded_packets(observation_id):
    kiss_path = Path(
        f"/tmp/.satnogs/grsat_{observation_id}.kiss"
    )

    if not kiss_path.is_file():
        return 0

    decoded_packets = 0

    for row in kiss_path.read_bytes().split(b"\xc0"):
        if row and row[0] == 0:
            decoded_packets += 1

    return decoded_packets


def write_daily_signal_log(
    observation_id,
    tle_value,
    observation_time,
    result,
):
    log_directory = Path(
        os.environ.get(
            "SATNOGS_SIGNAL_LOG_PATH",
            "/satnogs-logs",
        )
    )

    timestamp = parse_observation_time(observation_time)
    norad, satellite = parse_tle_metadata(tle_value)
    satellite = sanitize_log_value(satellite)
    decoded_packets = count_decoded_packets(
        observation_id
    )

    log_path = log_directory / (
        f"signal-{timestamp:%Y-%m-%d}.txt"
    )

    line = (
        f"{timestamp:%Y-%m-%dT%H:%M:%SZ} | "
        f"NORAD={norad} | "
        f"satellite={satellite} | "
        f"observation={observation_id} | "
        f"signal={result['signal']:.1f} dB | "
        f"noise={result['noise']:.1f} dB | "
        f"SNR_vid≈{result['snr_average']:.1f} dB | "
        f"SNR_burst(P95)≈{result['snr']:.1f} dB | "
        f"SNR_peak(P99)≈{result['snr_peak']:.1f} dB | "
        f"dekodetas_paketes={decoded_packets}"
    )

    log_directory.mkdir(parents=True, exist_ok=True)

    with log_path.open("a", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        handle.write(line + "\n")
        handle.flush()
        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)

    message(f"SNR LOG: {log_path}")


def find_waterfall(observation_id, wait_seconds):
    roots = [
        Path("/tmp/.satnogs"),
        Path("/var/lib/satnogs-client"),
    ]

    deadline = time.monotonic() + wait_seconds

    while True:
        candidates = []

        for root in roots:
            if not root.exists():
                continue

            for path in root.rglob("*.dat"):
                name = path.name.lower()

                if (
                    "waterfall" in name
                    and observation_id in path.name
                    and path.is_file()
                ):
                    candidates.append(path)

        if candidates:
            return max(
                candidates,
                key=lambda path: path.stat().st_mtime,
            )

        if time.monotonic() >= deadline:
            return None

        time.sleep(0.5)


def calculate_snr(path, baud):
    waterfall = Waterfall(str(path)).data

    spectrum = np.asarray(
        waterfall["data"]["spec"],
        dtype=np.float64,
    )

    frequency = np.asarray(
        waterfall["freq"],
        dtype=np.float64,
    )

    if spectrum.ndim != 2:
        raise RuntimeError(
            f"nepareiza waterfall forma: {spectrum.shape}"
        )

    if spectrum.shape[1] != frequency.size:
        if spectrum.shape[0] == frequency.size:
            spectrum = spectrum.T
        else:
            raise RuntimeError(
                "waterfall frekvenču izmērs nesakrīt"
            )

    if spectrum.shape[0] < 2:
        raise RuntimeError("waterfall nav pietiekami daudz rindu")

    frequency_span = float(np.max(np.abs(frequency)))

    if frequency_span <= 0:
        raise RuntimeError("nederīgs frekvenču diapazons")

    bin_width = float(
        np.median(np.abs(np.diff(frequency)))
    )

    if baud > 0:
        half_bandwidth = 0.8 * baud
    else:
        half_bandwidth = 12500.0

    half_bandwidth = max(
        half_bandwidth,
        3.0 * bin_width,
    )

    half_bandwidth = min(
        half_bandwidth,
        0.18 * frequency_span,
    )

    signal_mask = (
        np.abs(frequency) <= half_bandwidth
    )

    noise_mask = (
        (np.abs(frequency) >= 2.0 * half_bandwidth)
        & (
            np.abs(frequency)
            <= min(
                6.0 * half_bandwidth,
                0.80 * frequency_span,
            )
        )
    )

    if np.count_nonzero(noise_mask) < 10:
        noise_mask = (
            (np.abs(frequency) > half_bandwidth)
            & (np.abs(frequency) < 0.80 * frequency_span)
        )

    if np.count_nonzero(signal_mask) < 2:
        raise RuntimeError("signāla josla ir pārāk šaura")

    if np.count_nonzero(noise_mask) < 10:
        raise RuntimeError("trokšņa josla nav pieejama")

    linear_power = np.power(
        10.0,
        np.clip(spectrum, -250.0, 100.0) / 10.0,
    )

    total_power = np.mean(
        linear_power[:, signal_mask],
        axis=1,
    )

    noise_power = np.median(
        linear_power[:, noise_mask],
        axis=1,
    )

    noise_db_rows = 10.0 * np.log10(
        np.maximum(noise_power, 1e-30)
    )

    normal_noise = np.median(
        noise_db_rows[np.isfinite(noise_db_rows)]
    )

    signal_only_power = total_power - noise_power

    valid = (
        np.isfinite(total_power)
        & np.isfinite(noise_power)
        & (noise_power > 0)
        & (signal_only_power > 0)
        & (noise_db_rows > normal_noise - 10.0)
        & (noise_db_rows < normal_noise + 10.0)
    )

    if not np.any(valid):
        raise RuntimeError(
            "signāls nav droši atšķirams no trokšņa"
        )

    snr_rows = np.full(
        total_power.shape,
        np.nan,
        dtype=np.float64,
    )

    snr_rows[valid] = 10.0 * np.log10(
        signal_only_power[valid] / noise_power[valid]
    )

    valid_indexes = np.flatnonzero(
        np.isfinite(snr_rows)
    )

    threshold = np.percentile(
        snr_rows[valid_indexes],
        90.0,
    )

    strongest_indexes = valid_indexes[
        snr_rows[valid_indexes] >= threshold
    ]

    estimated_snr = float(
        np.median(snr_rows[strongest_indexes])
    )

    average_snr = float(
        10.0 * np.log10(
            np.mean(signal_only_power[valid_indexes])
            / np.mean(noise_power[valid_indexes])
        )
    )

    peak_snr = float(
        np.percentile(
            snr_rows[valid_indexes],
            99.0,
        )
    )

    selected_index = strongest_indexes[
        np.argmin(
            np.abs(
                snr_rows[strongest_indexes]
                - estimated_snr
            )
        )
    ]

    total_db = float(
        10.0 * np.log10(
            max(total_power[selected_index], 1e-30)
        )
    )

    noise_db = float(
        10.0 * np.log10(
            max(noise_power[selected_index], 1e-30)
        )
    )

    return {
        "snr": estimated_snr,
        "snr_average": average_snr,
        "snr_peak": peak_snr,
        "signal": total_db,
        "noise": noise_db,
        "bandwidth": 2.0 * half_bandwidth,
        "rows": spectrum.shape[0],
    }


def main():
    if len(sys.argv) < 2:
        message(
            "SNR KĻŪDA: vajadzīgs novērojuma ID"
        )
        return 2

    observation_id = sys.argv[1]
    baud = parse_baud(
        sys.argv[2] if len(sys.argv) > 2 else ""
    )
    tle_value = sys.argv[3] if len(sys.argv) > 3 else ""
    observation_time = (
        sys.argv[4] if len(sys.argv) > 4 else ""
    )

    wait_seconds = float(
        os.environ.get("SNR_WAIT_SECONDS", "5")
    )

    path = find_waterfall(
        observation_id,
        wait_seconds,
    )

    if path is None:
        message(
            "SNR NAV: "
            f"observation={observation_id}, "
            "waterfall .dat fails nav atrasts"
        )
        return 0

    try:
        result = calculate_snr(path, baud)
    except Exception as error:
        message(
            "SNR KĻŪDA: "
            f"observation={observation_id}, "
            f"{type(error).__name__}: {error}"
        )
        return 0

    message(
        "SNR INFO: "
        f"observation={observation_id}, "
        f"baud={baud:g}, "
        f"signal={result['signal']:.1f} dB, "
        f"noise={result['noise']:.1f} dB, "
        f"SNR_vid≈{result['snr_average']:.1f} dB, "
        f"SNR_burst(P95)≈{result['snr']:.1f} dB, "
        f"SNR_peak(P99)≈{result['snr_peak']:.1f} dB, "
        f"josla≈{result['bandwidth'] / 1000.0:.1f} kHz, "
        f"rindas={result['rows']}"
    )

    if tle_value and observation_time:
        try:
            write_daily_signal_log(
                observation_id,
                tle_value,
                observation_time,
                result,
            )
        except OSError as error:
            message(
                "SNR LOG KĻŪDA: "
                f"observation={observation_id}, "
                f"{type(error).__name__}: {error}"
            )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

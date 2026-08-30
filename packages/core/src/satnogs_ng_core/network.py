from __future__ import annotations

import asyncio
import json
from collections.abc import Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

from .station_config import StationConfig

OFFICIAL_NETWORK_API_URL = "https://network.satnogs.org/api/"

class NetworkResponseError(RuntimeError):
    pass

class SatnogsNetworkClient:
    def __init__(self, config: StationConfig, timeout: float = 45.0) -> None:
        if timeout <= 0:
            raise ValueError("network timeout must be positive")
        self._config = config
        self._timeout = timeout

    @property
    def station_id(self) -> int:
        return self._config.station_id

    def fetch_jobs(self) -> tuple[Mapping[str, object], ...]:
        params = urlencode({"ground_station": self._config.station_id, "lat": self._config.station_lat, "lon": self._config.station_lon, "alt": int(self._config.station_elev)})
        url = f"{urljoin(OFFICIAL_NETWORK_API_URL, 'jobs/')}?{params}"
        request = Request(url, headers={"Accept": "application/json", "Authorization": f"Token {self._config.api_token}", "User-Agent": "YL3GBC-SatNOGS-NG/0.1"})
        try:
            with urlopen(request, timeout=self._timeout) as response:
                payload = json.load(response)
        except HTTPError as error:
            raise NetworkResponseError(f"SatNOGS Network returned HTTP {error.code}") from error
        except (URLError, TimeoutError) as error:
            raise NetworkResponseError("SatNOGS Network request failed") from error
        if not isinstance(payload, list):
            raise NetworkResponseError("SatNOGS Network jobs response must be a list")
        jobs: list[Mapping[str, object]] = []
        for item in payload:
            if not isinstance(item, dict) or not isinstance(item.get("id"), int) or not isinstance(item.get("start"), str):
                raise NetworkResponseError("SatNOGS Network returned an invalid job")
            jobs.append(item)
        return tuple(jobs)

    async def fetch_jobs_async(self) -> tuple[Mapping[str, object], ...]:
        return await asyncio.to_thread(self.fetch_jobs)

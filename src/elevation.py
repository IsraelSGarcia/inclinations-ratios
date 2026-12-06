from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import srtm  # type: ignore


@dataclass(frozen=True)
class ElevationResult:
    elevation_m: float | None
    source: str


class ElevationProvider:
    def get_elevation_m(self, lat: float, lon: float) -> ElevationResult:  # pragma: no cover
        raise NotImplementedError

    def get_many(self, lats: Iterable[float], lons: Iterable[float]) -> list[ElevationResult]:
        return [self.get_elevation_m(lat, lon) for lat, lon in zip(lats, lons, strict=True)]


class SrtmPyProvider(ElevationProvider):
    """
    Default elevation provider.

    Uses `srtm.py` which downloads and caches SRTM tiles as needed.
    """

    def __init__(self) -> None:
        self._data = srtm.get_data()

    def get_elevation_m(self, lat: float, lon: float) -> ElevationResult:
        elev = self._data.get_elevation(lat, lon)
        return ElevationResult(elevation_m=elev, source="SRTM(srtm.py)")


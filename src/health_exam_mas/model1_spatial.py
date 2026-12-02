"""Versioned directed travel inputs for the coordinated six-station simulation."""

from collections.abc import Mapping
from dataclasses import dataclass, fields
from math import isfinite
from types import MappingProxyType
from typing import ClassVar

from .model0 import ENTRY_LOCATION
from .model1_config import Model1Config
from .model1_stochastic import Stage2DayInputs, generate_stage2_day_inputs
from .model1_v11 import PUBLIC_ROUTE, PatientRouteRules


# Lv et al. (2026), p. 12, Table 11. Rows are origins, columns are destinations.
_P11_ROWS = (
    (0, .47, .34, .48, .09, .50),
    (.44, 0, .13, .05, .22, .20),
    (.31, .13, 0, .14, .22, .16),
    (.45, .05, .14, 0, .36, .17),
    (.09, .25, .25, .39, 0, .40),
    (.47, .20, .16, .17, .37, 0),
)
_P11 = {s: dict(zip(PUBLIC_ROUTE, row, strict=True))
        for s, row in zip(PUBLIC_ROUTE, _P11_ROWS, strict=True)}
_UNIFORM = {s: {t: float(t != s) for t in PUBLIC_ROUTE} for s in PUBLIC_ROUTE}
_P11_VERSION = "P11-table11-six-station-v1"
_T0_VERSION = "uniform-one-minute-v1"


@dataclass(frozen=True)
class TravelMatrix:
    profile: str
    version: str
    minutes: Mapping[str, Mapping[str, float]]

    def __post_init__(self):
        if self.profile not in ("T0", "T1") or not isinstance(self.version, str) or not self.version.strip():
            raise ValueError("Travel requires a supported profile and a matrix version")
        stations = set(PUBLIC_ROUTE)
        if not isinstance(self.minutes, Mapping) or self.minutes.keys() != stations:
            raise ValueError("Travel matrix must contain all six origin stations")
        rows = {}
        for origin, row in self.minutes.items():
            if not isinstance(row, Mapping) or row.keys() != stations:
                raise ValueError(f"Expected six destination stations for {origin}")
            for dest, value in row.items():
                if type(value) not in (int, float) or not isfinite(value) or value < 0:
                    raise ValueError(f"Invalid travel time for {origin} -> {dest}")
            if row[origin] != 0:
                raise ValueError(f"Nonzero travel matrix diagonal for {origin}")
            rows[origin] = MappingProxyType(dict(row))
        if self.profile == "T0" and (rows != _UNIFORM or self.version != _T0_VERSION):
            raise ValueError("T0 requires the uniform one-minute matrix and version")
        if self.profile == "T1" and self.version == _T0_VERSION:
            raise ValueError("T0 version conflicts with T1 profile")
        if self.version == _P11_VERSION and rows != _P11:
            raise ValueError("Matrix differs from the named P11 version")
        object.__setattr__(self, "minutes", MappingProxyType(rows))

    def path(self, route: tuple[str, ...]) -> tuple[tuple[str, str, float], ...]:
        if not route or any(s not in self.minutes for s in route):
            raise ValueError("Travel path requires a nonempty route of known stations")
        legs = [(ENTRY_LOCATION, route[0], 0.0)]
        legs.extend((a, b, self.minutes[a][b]) for a, b in zip(route, route[1:]))
        return tuple(legs)


T0 = TravelMatrix("T0", _T0_VERSION, _UNIFORM)
T1 = TravelMatrix("T1", _P11_VERSION, _P11)


@dataclass(frozen=True)
class Stage3DayInputs(Stage2DayInputs):
    schema_version: ClassVar[str] = "model1/v1.1-stage3"
    travel: TravelMatrix

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.travel, TravelMatrix):
            raise ValueError("A validated travel matrix is required")
        if self.centre.inter_station_travel != 1:
            raise ValueError("Stage 3 requires the historical scalar travel setting of one minute")

    @classmethod
    def from_stage2(cls, day: Stage2DayInputs, travel: TravelMatrix = T1):
        """Attach space to a realised stochastic day without consuming any randomness."""
        stochastic = {f.name: getattr(day, f.name) for f in fields(Stage2DayInputs)}
        return cls(**stochastic, travel=travel)

    @property
    def travel_paths(self):
        return {p.patient_id: self.travel.path(p.route) for p in self.arrivals}

    def travel_times(self, config: Model1Config) -> dict[tuple[str, str], float]:
        times = {(a, b): minutes for a, row in self.travel.minutes.items() for b, minutes in row.items()}
        times.update({(ENTRY_LOCATION, s): 0.0 for s in PUBLIC_ROUTE})
        return times

    def _record(self):
        record = super()._record()
        record["travel"] = dict(profile=self.travel.profile, version=self.travel.version,
                                minutes={s: dict(row) for s, row in self.travel.minutes.items()})
        record["travel_paths"] = self.travel_paths
        return record

    @classmethod
    def _from_record(cls, payload):
        travel = TravelMatrix(**payload["travel"])
        day = super()._from_record(payload, travel=travel)
        paths = {pid: [list(leg) for leg in legs] for pid, legs in day.travel_paths.items()}
        if payload["travel_paths"] != paths:
            raise ValueError("Stored travel paths conflict with the patient routes or matrix")
        return day


def generate_stage3_day_inputs(config: Model1Config, seed: int, *, profile: str = "A0",
                               rules: PatientRouteRules = PatientRouteRules(),
                               station_cvs: Mapping[str, float] | None = None,
                               travel: TravelMatrix = T1) -> Stage3DayInputs:
    day = generate_stage2_day_inputs(config, seed, profile=profile, rules=rules, station_cvs=station_cvs)
    return Stage3DayInputs.from_stage2(day, travel)

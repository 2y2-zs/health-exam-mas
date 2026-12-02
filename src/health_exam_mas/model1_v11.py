"""Stage 1 patient plans for replay by the coordinated Model 1 FCFS runner."""

import json
from dataclasses import dataclass, replace
from graphlib import CycleError, TopologicalSorter
from random import Random
from typing import ClassVar

from .model0 import PackageConfig, eligible_stations
from .model1_config import Model1Config
from .model1_inputs import DayInputs, generate_arrival_times, sample_visit_durations


PUBLIC_ROUTE = ("BD", "ECG", "IM", "OPH", "XR", "US")
CORE = PUBLIC_ROUTE[:4]


@dataclass(frozen=True)
class PatientRouteRules:
    xr_probability: float = 0.60
    us_probability: float = 0.25
    mode: str = "R1"
    predecessors: frozenset[tuple[str, str]] = frozenset()

    def __post_init__(self) -> None:
        if self.mode not in ("R0", "R1", "R2"):
            raise ValueError(f"Unknown route mode: {self.mode!r}")
        for p in (self.xr_probability, self.us_probability):
            if not 0 <= p <= 1:
                raise ValueError("Optional exam probabilities must be in [0, 1]")
        edges = frozenset(self.predecessors)
        object.__setattr__(self, "predecessors", edges)
        graph = TopologicalSorter()
        for before, after in edges:
            if before not in PUBLIC_ROUTE or after not in PUBLIC_ROUTE:
                raise ValueError(f"Unknown predecessor endpoint: {before} -> {after}")
            graph.add(after, before)
        try:
            graph.prepare()
        except CycleError as exc:
            raise ValueError("Cycle in exam predecessors") from exc

        # Reject incompatible rules even on a day with no arrivals.
        for xr, px in ((False, 1 - self.xr_probability), (True, self.xr_probability)):
            for us, pu in ((False, 1 - self.us_probability), (True, self.us_probability)):
                if px > 0 and pu > 0:
                    self.package(xr, us)

    def package(self, xr: bool, us: bool) -> PackageConfig:
        order = CORE + (("XR",) if xr else ()) + (("US",) if us else ())
        required = frozenset(order)
        edges = frozenset((a, b) for a, b in self.predecessors if b in required)
        for before, after in edges:
            if before not in required:
                raise ValueError(f"Unresolved prerequisite {before} for {after}")
            if self.mode == "R1" and after == "BD":
                raise ValueError("R1 requires BD to be eligible first")
            if self.mode == "R0" and order.index(before) >= order.index(after):
                raise ValueError("R0 public order violates predecessors")
        return PackageConfig(required, order, edges)


def _draw_route(package: PackageConfig, mode: str, rng: Random) -> tuple[str, ...]:
    """Draw uniformly at each decision from the eligible unfinished exams."""
    if mode == "R0":
        return package.fixed_route
    route = ["BD"] if mode == "R1" else []
    completed = set(route)
    while completed != package.required_tests:
        candidates = sorted(eligible_stations(package, completed))
        if not candidates:
            raise ValueError("No legal route continuation")
        station = rng.choice(candidates)
        route.append(station)
        completed.add(station)
    return tuple(route)


@dataclass(frozen=True)
class V11Arrival:
    patient_id: str
    patient_rank: int
    at: float
    xr_mark: float
    us_mark: float
    sex_mark: float
    rules: PatientRouteRules
    route: tuple[str, ...]

    def __post_init__(self) -> None:
        if any(not 0 <= u < 1 for u in (self.xr_mark, self.us_mark, self.sex_mark)):
            raise ValueError("Patient marks must be in [0, 1)")
        object.__setattr__(self, "route", tuple(self.route))

    @property
    def needs_xr(self) -> bool:
        return self.xr_mark < self.rules.xr_probability

    @property
    def needs_us(self) -> bool:
        return self.us_mark < self.rules.us_probability

    @property
    def package_name(self) -> str:
        return "Core" + (" + XR" if self.needs_xr else "") + (" + US" if self.needs_us else "")

    @property
    def sex(self) -> str:
        return "F" if self.sex_mark < 0.5 else "M"

    def resolve_package(self, config: Model1Config) -> PackageConfig:
        package = self.rules.package(self.needs_xr, self.needs_us)
        if self.rules.mode == "R0" and self.route != package.fixed_route:
            raise ValueError("R0 patient route differs from public order")
        if self.rules.mode == "R1" and self.route[:1] != ("BD",):
            raise ValueError("R1 patient route must begin with BD")
        # The coordinator checks permutation, managed stations and all edges before dispatch.
        return replace(package, fixed_route=self.route)


@dataclass(frozen=True)
class V11DayInputs(DayInputs):
    schema_version: ClassVar[str] = "model1/v1.1-stage1"
    seed: int
    rules: PatientRouteRules
    arrivals: tuple[V11Arrival, ...]

    def __post_init__(self) -> None:
        super().__post_init__()
        if any(p.rules != self.rules for p in self.arrivals):
            raise ValueError("Patient and day route rules differ")

    def _record(self) -> dict:
        rules = self.rules
        return {
            "schema_version": self.schema_version,
            "seed": self.seed,
            "rules": {"mode": rules.mode, "xr_probability": rules.xr_probability,
                      "us_probability": rules.us_probability, "predecessors": sorted(rules.predecessors)},
            "arrivals": [
                {"patient_id": p.patient_id, "patient_rank": p.patient_rank, "at": p.at,
                 "xr_mark": p.xr_mark, "us_mark": p.us_mark, "sex_mark": p.sex_mark, "route": p.route}
                for p in self.arrivals
            ],
            "service_minutes": _group_visits(self.service_minutes),
        }

    def to_json(self) -> str:
        return json.dumps(self._record(), sort_keys=True, allow_nan=False)

    @classmethod
    def from_json(cls, record: str) -> "V11DayInputs":
        payload = json.loads(record)
        if payload["schema_version"] == cls.schema_version:
            return cls._from_record(payload)
        if cls is V11DayInputs:
            from .model1_stochastic import Stage2DayInputs
            if payload["schema_version"] == Stage2DayInputs.schema_version:
                return Stage2DayInputs._from_record(payload)
            from .model1_spatial import Stage3DayInputs
            if payload["schema_version"] == Stage3DayInputs.schema_version:
                return Stage3DayInputs._from_record(payload)
        raise ValueError("Unsupported V1.1 input schema")

    @classmethod
    def _from_record(cls, payload: dict) -> "V11DayInputs":
        return cls(**_patient_fields(payload))


def _group_visits(values):
    visits = {}
    for (pid, station), value in values.items():
        visits.setdefault(pid, {})[station] = value
    return visits


def _flatten_visits(visits):
    return {(pid, station): value for pid, stations in visits.items()
            for station, value in stations.items()}


def _patient_fields(payload):
    options = dict(payload["rules"])
    options["predecessors"] = frozenset(tuple(edge) for edge in options["predecessors"])
    rules = PatientRouteRules(**options)
    patients = tuple(V11Arrival(**p, rules=rules) for p in payload["arrivals"])
    return dict(arrivals=patients, service_minutes=_flatten_visits(payload["service_minutes"]),
                seed=payload["seed"], rules=rules)


def generate_v11_day_inputs(
    config: Model1Config, seed: int, rules: PatientRouteRules = PatientRouteRules()
) -> V11DayInputs:
    """Use the existing HPP centre with V1.1 package, sex, route and visit streams."""
    _check_patient_config(config)
    prefix = f"model1/v1.1-stage1/{seed}"
    times = generate_arrival_times(config, Random(f"model1/arrival/{seed}"))
    arrivals = _patient_plans(times, rules, prefix)

    def service_stream(patient_id: str, station_id: str) -> Random:
        return Random(f"{prefix}/{patient_id}/service/{station_id}")

    durations = sample_visit_durations(config, arrivals, service_stream)
    return V11DayInputs(arrivals, durations, seed, rules)


def _check_patient_config(config: Model1Config) -> None:
    if config.sex_probabilities != {"F": 0.5, "M": 0.5}:
        raise ValueError("V1.1 requires the specified 50:50 sex mix")
    if set(config.station_capacities) != set(PUBLIC_ROUTE):
        raise ValueError("V1.1 requires all six examination stations")


def _patient_plans(times, rules, prefix) -> tuple[V11Arrival, ...]:
    arrivals = []
    for rank, at in enumerate(times, start=1):
        pid = f"p{rank}"
        xr = Random(f"{prefix}/{pid}/xr").random()
        us = Random(f"{prefix}/{pid}/us").random()
        sex = Random(f"{prefix}/{pid}/sex").random()
        package = rules.package(xr < rules.xr_probability, us < rules.us_probability)
        route = _draw_route(package, rules.mode, Random(f"{prefix}/{pid}/route"))
        arrivals.append(V11Arrival(pid, rank, at, xr, us, sex, rules, route))
    return tuple(arrivals)

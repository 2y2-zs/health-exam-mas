"""Stage 2 exogenous inputs for the existing coordinated FCFS runner."""

from bisect import bisect_right
from collections.abc import Mapping
from dataclasses import asdict, dataclass, replace
from itertools import accumulate
from math import inf, isclose, isfinite, nextafter
from random import Random
from types import MappingProxyType
from typing import ClassVar

import numpy as np
from scipy.special import gammaincinv

from .model1_config import Model1Config, default_model1_config
from .model1_v11 import (
    PUBLIC_ROUTE, PatientRouteRules, V11DayInputs, _check_patient_config, _flatten_visits,
    _group_visits, _patient_fields, _patient_plans,
)


# Relative masses per one-hour bin. Divide by their sum for the conditional CDF.
_WEIGHTS = {"A0": (1,) * 8, "A1": (60, 55, 45, 35, 30, 25, 20, 10),
            "A2": (46, 66, 28, 10, 0, 0, 0, 0)}
_CDF = {name: (0., *(v / sum(w) for v in accumulate(w))) for name, w in _WEIGHTS.items()}


def daily_intensity(demand: float) -> float:
    total = 8.0 * demand
    if not isfinite(total) or total < 0:
        raise ValueError("Eight-hour demand must be finite and nonnegative")
    return total


def _boundaries(profile: str) -> tuple[float, ...]:
    try:
        return _CDF[profile]
    except KeyError as exc:
        raise ValueError(f"Unknown arrival profile: {profile!r}") from exc


def cumulative_intensity(profile: str, demand: float, minute: float) -> float:
    """Expected registrations up to minute t, including the flat A2 tail."""
    bounds = _boundaries(profile)
    total = daily_intensity(demand)
    if not 0 <= minute <= 480:
        raise ValueError("Arrival time must be in [0, 480]")
    if minute == 480:
        return total
    hour, offset = divmod(minute, 60)
    i = int(hour)
    return total * (bounds[i] + (bounds[i + 1] - bounds[i]) * (offset / 60))


def arrival_time(profile: str, quantile: float) -> float:
    """Inverse conditional arrival CDF; at one return the last positive bin's end."""
    bounds = _boundaries(profile)
    if not 0 <= quantile <= 1:
        raise ValueError("Arrival quantile must be in [0, 1]")
    if quantile == 1:
        return 60.0 * bounds.index(1.)
    hour = bisect_right(bounds, quantile) - 1
    fraction = (quantile - bounds[hour]) / (bounds[hour + 1] - bounds[hour])
    # Rounding just below a boundary must not move a registration into the next bin.
    return min(60.0 * (hour + fraction), nextafter(60.0 * (hour + 1), -inf))


def _uniform(rng: Random) -> float:
    # random() excludes 1; resample the possible zero before either inverse CDF.
    u = rng.random()
    while u == 0:
        u = rng.random()
    return u


def shared_arrival_quantiles(demand: float, seed: int) -> tuple[float, ...]:
    total = daily_intensity(demand)
    key = f"model1/v1.1-stage2/{seed}/arrival/{float(demand).hex()}"
    count_seed = Random(f"{key}/count").getrandbits(128)
    n = np.random.Generator(np.random.PCG64(count_seed)).poisson(total)
    positions = Random(f"{key}/position")
    return tuple(sorted(_uniform(positions) for _ in range(n)))


def gamma_parameters(mean: float, cv: float) -> tuple[float, float]:
    variance_factor = cv * cv
    if not isfinite(cv) or cv <= 0 or variance_factor == 0 or not isfinite(variance_factor):
        raise ValueError("Service CV must yield a finite positive squared CV")
    shape, scale = 1 / variance_factor, mean * variance_factor
    if not (isfinite(shape) and isfinite(scale) and shape > 0 and scale > 0):
        raise ValueError("Gamma shape and scale must be finite and positive")
    return shape, scale


def service_time(mean: float, cv: float, quantile: float) -> float:
    if not 0 < quantile < 1:
        raise ValueError("Service quantile must be in (0, 1)")
    shape, scale = gamma_parameters(mean, cv)
    value = float(gammaincinv(shape, quantile)) * scale
    if not isfinite(value) or value <= 0:
        raise ValueError("Gamma quantile produced an unrepresentable service duration")
    return value


@dataclass(frozen=True)
class CentreInputs:
    """Effective centre settings for replay, in stable station order."""
    version: ClassVar[str] = "six-station-stage2"
    demand: float
    cutoff: float
    entry_travel: float
    inter_station_travel: float
    default_cv: float
    capacities: tuple[tuple[str, int], ...]
    service_means: tuple[tuple[str, str, float], ...]
    station_cvs: tuple[tuple[str, float], ...]

    @classmethod
    def capture(cls, config: Model1Config, overrides: Mapping[str, float]):
        _check_patient_config(config)
        daily_intensity(config.arrival_rate_per_hour)
        if config.admission_horizon_minutes != 480:
            raise ValueError("Stage 2 requires the eight-hour admission horizon")
        travel = config.inter_station_travel_minutes
        if config.entry_travel_minutes != 0 or not isfinite(travel) or travel <= 0:
            raise ValueError("Expected zero entry and finite positive inter-station travel")
        gamma_parameters(1., config.service_cv)
        if set(overrides) - set(PUBLIC_ROUTE):
            raise ValueError("Unknown station in CV overrides")
        cvs = {s: overrides.get(s, config.service_cv) for s in PUBLIC_ROUTE}
        for s, cv in cvs.items():
            for sex in ("M", "F"):
                gamma_parameters(config.service_mean_minutes(s, sex), cv)
            cap = config.station_capacities[s]
            if not isinstance(cap, int) or cap < 1:
                raise ValueError(f"Invalid station capacity for {s}")
        means = sorted((s, sex or "", m) for (s, sex), m in config.service_means_minutes.items())
        return cls(config.arrival_rate_per_hour, config.admission_horizon_minutes,
                   config.entry_travel_minutes, config.inter_station_travel_minutes, config.service_cv,
                   tuple(sorted(config.station_capacities.items())), tuple(means), tuple(sorted(cvs.items())))

    def as_config(self) -> Model1Config:
        return replace(default_model1_config(arrival_rate_per_hour=self.demand),
                       station_capacities=dict(self.capacities),
                       service_means_minutes={(s, sex or None): m for s, sex, m in self.service_means},
                       service_cv=self.default_cv, admission_horizon_minutes=self.cutoff,
                       entry_travel_minutes=self.entry_travel, inter_station_travel_minutes=self.inter_station_travel)


@dataclass(frozen=True)
class Stage2DayInputs(V11DayInputs):
    schema_version: ClassVar[str] = "model1/v1.1-stage2"
    centre: CentreInputs
    profile: str
    arrival_quantiles: tuple[float, ...]
    service_quantiles: Mapping[tuple[str, str], float]

    def __post_init__(self):
        super().__post_init__()
        _boundaries(self.profile)
        qs = tuple(self.arrival_quantiles)
        object.__setattr__(self, "arrival_quantiles", qs)
        object.__setattr__(self, "service_quantiles", MappingProxyType(dict(self.service_quantiles)))
        if len(qs) != len(self.arrivals) or (self.centre.demand == 0 and qs):
            raise ValueError("Arrival quantiles do not match the daily population")
        expected_visits = set()
        previous = 0.
        for rank, (p, u) in enumerate(zip(self.arrivals, qs, strict=True), start=1):
            if not (0 < u < 1 and previous <= u and p.at == arrival_time(self.profile, u)):
                raise ValueError("Inconsistent arrival quantile or registration time")
            if (p.patient_rank, p.patient_id) != (rank, f"p{rank}"):
                raise ValueError("Registration rank or patient ID mismatch")
            previous = u
            exams = p.rules.package(p.needs_xr, p.needs_us).required_tests
            expected_visits.update((p.patient_id, s) for s in exams)
        if self.service_minutes.keys() != expected_visits or self.service_quantiles.keys() != expected_visits:
            raise ValueError("Service inputs do not match required visits")
        if any(not 0 < u < 1 for u in self.service_quantiles.values()):
            raise ValueError("Invalid stored service quantile")
        if any(not isfinite(x) or x <= 0 for x in self.service_minutes.values()):
            raise ValueError("Invalid stored service duration")

    def replay_config(self, supplied: Model1Config | None) -> Model1Config:
        if supplied is not None:
            snapshot = CentreInputs.capture(supplied, dict(self.centre.station_cvs))
            if snapshot != self.centre:
                raise ValueError("External centre configuration conflicts with recorded inputs")
        return self.centre.as_config()

    def _record(self):
        record = super()._record()
        for row, patient in zip(record["arrivals"], self.arrivals, strict=True):
            row["package_name"] = patient.package_name
        record.update(centre_version=self.centre.version, centre=asdict(self.centre),
                      profile=self.profile, arrival_quantiles=self.arrival_quantiles,
                      service_quantiles=_group_visits(self.service_quantiles))
        return record

    @classmethod
    def _from_record(cls, payload, **extensions):
        if payload["centre_version"] != CentreInputs.version:
            raise ValueError("Unknown centre configuration version")
        settings = dict(payload["centre"])
        for name in ("capacities", "service_means", "station_cvs"):
            settings[name] = tuple(tuple(row) for row in settings[name])
        centre = CentreInputs(**settings)
        config = centre.as_config()
        cvs = dict(centre.station_cvs)
        if CentreInputs.capture(config, cvs) != centre:
            raise ValueError("Inconsistent centre settings")
        labels = [row.pop("package_name") for row in payload["arrivals"]]
        fields = _patient_fields(payload)
        if labels != [p.package_name for p in fields["arrivals"]]:
            raise ValueError("Stored package disagrees with patient marks")
        day = cls(**fields, centre=centre, profile=payload["profile"],
                  arrival_quantiles=tuple(payload["arrival_quantiles"]),
                  service_quantiles=_flatten_visits(payload["service_quantiles"]), **extensions)
        for patient in day.arrivals:
            package = patient.resolve_package(config)
            for station in package.required_tests:
                key = (patient.patient_id, station)
                mean = config.service_mean_minutes(station, patient.sex)
                expected = service_time(mean, cvs[station], day.service_quantiles[key])
                if not isclose(day.service_minutes[key], expected, rel_tol=1e-12):
                    raise ValueError(f"Stored Gamma duration disagrees with its quantile for {key}")
        return day


def generate_stage2_day_inputs(config: Model1Config, seed: int, *, profile: str = "A0",
                               rules: PatientRouteRules = PatientRouteRules(),
                               station_cvs: Mapping[str, float] | None = None) -> Stage2DayInputs:
    centre = CentreInputs.capture(config, {} if station_cvs is None else station_cvs)
    _boundaries(profile)
    positions = shared_arrival_quantiles(centre.demand, seed)
    times = (arrival_time(profile, u) for u in positions)
    # Keep Stage 1 patient and route marks for every common patient ID.
    arrivals = _patient_plans(times, rules, f"model1/v1.1-stage1/{seed}")
    cvs = dict(centre.station_cvs)
    quantiles, minutes = {}, {}
    for p in arrivals:
        for s in p.route:
            visit = (p.patient_id, s)
            rng = Random(f"model1/v1.1-stage2/{seed}/{p.patient_id}/service/{s}")
            quantiles[visit] = _uniform(rng)
            minutes[visit] = service_time(config.service_mean_minutes(s, p.sex), cvs[s], quantiles[visit])
    return Stage2DayInputs(arrivals, minutes, seed, rules, centre, profile, positions, quantiles)

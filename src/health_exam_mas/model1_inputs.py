"""Generate exogenous inputs for a Model 1 run."""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from math import fsum, isclose, isfinite
from random import Random
from types import MappingProxyType
from typing import Protocol

from .model0 import ENTRY_LOCATION, PackageConfig
from .model1_config import Model1Config


class PatientPlan(Protocol):
    """Registration and exam information available before dispatch."""

    @property
    def patient_id(self) -> str: ...
    @property
    def patient_rank(self) -> int: ...
    @property
    def at(self) -> float: ...
    @property
    def sex(self) -> str: ...
    @property
    def package_name(self) -> str: ...
    def resolve_package(self, config: Model1Config) -> PackageConfig: ...


@dataclass(frozen=True)
class ArrivalInput:
    """A planned arrival that can be reused in a fresh simulation."""

    patient_id: str
    at: float
    patient_rank: int
    package_name: str
    sex: str

    def resolve_package(self, config: Model1Config) -> PackageConfig:
        try:
            return config.packages[self.package_name]
        except KeyError as exc:
            raise ValueError(f"Unknown package: {self.package_name!r}") from exc


@dataclass(frozen=True)
class DayInputs:
    """Reusable arrivals and service durations for one simulation day."""

    arrivals: tuple[PatientPlan, ...]
    service_minutes: Mapping[tuple[str, str], float]

    def __post_init__(self) -> None:
        object.__setattr__(self, "arrivals", tuple(self.arrivals))
        object.__setattr__(self, "service_minutes", MappingProxyType(dict(self.service_minutes)))

    def replay_config(self, supplied: Model1Config | None) -> Model1Config:
        if supplied is None:
            raise ValueError("Historical inputs require the original centre configuration")
        return supplied

    def travel_times(self, config: Model1Config) -> dict[tuple[str, str], float]:
        """The historical uniform travel model, including the entry leg."""
        if config.entry_travel_minutes != 0.0:
            raise ValueError("Model 1 FCFS requires zero entry travel time")
        minutes = config.inter_station_travel_minutes
        if not isfinite(minutes) or minutes <= 0:
            raise ValueError("Inter-station travel time must be finite and positive")
        stations = config.station_capacities
        times = {(a, b): minutes for a in stations for b in stations if a != b}
        times.update({(ENTRY_LOCATION, s): 0.0 for s in stations})
        return times


def generate_arrival_times(config: Model1Config, rng: Random) -> list[float]:
    """Sample Poisson-process arrival times in minutes through the cutoff."""
    rate_per_minute = config.arrival_rate_per_hour / 60.0
    horizon = config.admission_horizon_minutes
    if not isfinite(rate_per_minute) or rate_per_minute <= 0:
        raise ValueError("Arrival rate must be finite and positive")
    if not isfinite(horizon) or horizon < 0:
        raise ValueError("Admission horizon must be finite and nonnegative")

    arrivals: list[float] = []
    time = 0.0
    while time < horizon:
        next_time = time + rng.expovariate(rate_per_minute)
        if next_time > horizon:
            break
        if not next_time > time:
            raise RuntimeError("Sampled arrival time did not advance")
        arrivals.append(next_time)
        time = next_time
    return arrivals


def _categorical_weights(
    probabilities: Mapping[str, float], label: str
) -> tuple[tuple[str, ...], tuple[float, ...]]:
    # Keep seeded draws stable across equivalent mappings.
    labels = tuple(sorted(probabilities))
    weights = tuple(probabilities[name] for name in labels)
    if any(not isfinite(weight) or not 0.0 <= weight <= 1.0 for weight in weights):
        raise ValueError(f"{label} probabilities must be finite and in [0, 1]")
    if not isclose(fsum(weights), 1.0, rel_tol=0.0, abs_tol=1e-12):
        raise ValueError(f"{label} probabilities must sum to one")
    return labels, weights


def generate_patient_arrivals(
    config: Model1Config,
    *,
    arrival_rng: Random,
    package_rng: Random,
    sex_rng: Random,
) -> tuple[ArrivalInput, ...]:
    """Register patients in arrival order using separately seeded streams."""
    if len({id(arrival_rng), id(package_rng), id(sex_rng)}) != 3:
        raise ValueError("Arrival, package and sex require separate random generators")
    if config.package_probabilities.keys() != config.packages.keys():
        raise ValueError("Package probabilities must match the configured packages")

    package_names, package_weights = _categorical_weights(
        config.package_probabilities, "Package"
    )
    sex_labels, sex_weights = _categorical_weights(config.sex_probabilities, "Sex")
    times = generate_arrival_times(config, arrival_rng)
    packages = package_rng.choices(package_names, weights=package_weights, k=len(times))
    sexes = sex_rng.choices(sex_labels, weights=sex_weights, k=len(times))

    records = zip(times, packages, sexes, strict=True)
    return tuple(
        ArrivalInput(
            patient_id=f"p{rank}", at=at, patient_rank=rank, package_name=package, sex=sex
        )
        for rank, (at, package, sex) in enumerate(records, start=1)
    )


def generate_service_durations(
    config: Model1Config,
    arrivals: Iterable[PatientPlan],
    rng: Random,
) -> dict[tuple[str, str], float]:
    """Preserve the sequential V1.0 service stream and visit order."""
    return sample_visit_durations(config, arrivals, lambda patient_id, station_id: rng)


def sample_visit_durations(
    config: Model1Config,
    arrivals: Iterable[PatientPlan],
    visit_rng: Callable[[str, str], Random],
) -> dict[tuple[str, str], float]:
    """Sample one Gamma service need per required patient-station visit, in minutes."""
    cv = config.service_cv
    if not isfinite(cv) or cv <= 0.0:
        raise ValueError("Service CV must be finite and positive")
    inverse_cv = 1.0 / cv
    shape = inverse_cv * inverse_cv
    # Random.gammavariate uses twice the shape internally.
    if shape <= 0.0 or not isfinite(2.0 * shape):
        raise ValueError("Service CV yields an invalid Gamma shape")

    # Validate all visit inputs before consuming any service draws.
    scales: dict[tuple[str, str], float] = {}
    seen_ids: set[str] = set()
    ordered = sorted(arrivals, key=lambda patient: (patient.patient_rank, patient.patient_id))
    for patient in ordered:
        if patient.patient_id in seen_ids:
            raise ValueError(f"Duplicate patient ID: {patient.patient_id!r}")
        seen_ids.add(patient.patient_id)
        package = patient.resolve_package(config)
        for station_id in sorted(package.required_tests):
            if station_id not in config.station_capacities:
                raise ValueError(f"Unconfigured station: {station_id!r}")
            try:
                mean = config.service_mean_minutes(station_id, patient.sex)
            except KeyError as exc:
                raise ValueError(
                    f"Missing service mean for {station_id!r} and sex {patient.sex!r}"
                ) from exc
            if not isfinite(mean) or mean <= 0.0:
                raise ValueError(f"Service mean for {station_id!r} must be finite and positive")
            scale = mean / shape
            if not isfinite(scale) or scale <= 0.0:
                raise ValueError(f"Service mean for {station_id!r} yields an invalid Gamma scale")
            scales[patient.patient_id, station_id] = scale

    durations: dict[tuple[str, str], float] = {}
    for visit, scale in scales.items():
        source = visit_rng(*visit)
        minutes = source.gammavariate(shape, scale)
        if not isfinite(minutes) or minutes <= 0.0:
            raise RuntimeError(f"Invalid sampled service duration for {visit!r}: {minutes!r}")
        durations[visit] = minutes
    return durations


def generate_day_inputs(config: Model1Config, seed: int) -> DayInputs:
    """Generate a day using separate, reproducibly seeded random streams."""
    arrivals = generate_patient_arrivals(
        config,
        arrival_rng=Random(f"model1/arrival/{seed}"),
        package_rng=Random(f"model1/package/{seed}"),
        sex_rng=Random(f"model1/sex/{seed}"),
    )
    service_minutes = generate_service_durations(
        config, arrivals, Random(f"model1/service/{seed}")
    )
    return DayInputs(arrivals=arrivals, service_minutes=service_minutes)

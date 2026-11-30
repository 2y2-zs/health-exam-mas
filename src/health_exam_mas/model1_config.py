"""Inputs for the literature-informed Model 1 FCFS scenario."""

from collections.abc import Mapping
from dataclasses import dataclass

from .model0 import PackageConfig


@dataclass(frozen=True)
class Model1Config:
    station_capacities: Mapping[str, int]
    service_means_minutes: Mapping[tuple[str, str | None], float]
    packages: Mapping[str, PackageConfig]
    package_probabilities: Mapping[str, float]
    sex_probabilities: Mapping[str, float]
    arrival_rate_per_hour: float
    service_cv: float
    admission_horizon_minutes: float
    entry_travel_minutes: float
    inter_station_travel_minutes: float

    def service_mean_minutes(self, station_id: str, sex: str) -> float:
        """Use a sex-specific mean when configured, otherwise the station mean."""
        specific_mean = self.service_means_minutes.get((station_id, sex))
        if specific_mean is not None:
            return specific_mean
        return self.service_means_minutes[(station_id, None)]


def default_model1_config(*, arrival_rate_per_hour: float = 35.0) -> Model1Config:
    """Build a fresh scenario configuration. Time values are in minutes."""
    route_order = ("BD", "ECG", "IM", "OPH", "XR", "US")
    routes = {"P1": route_order[:4], "P2": route_order[:5], "P3": route_order}
    return Model1Config(
        station_capacities={"US": 4, "ECG": 2, "BD": 3, "IM": 1, "XR": 1, "OPH": 1},
        service_means_minutes={
            ("US", "M"): 7.32,
            ("US", "F"): 11.37,
            ("ECG", None): 3.0,
            ("BD", None): 0.8,
            ("IM", None): 1.25,
            ("XR", None): 1.0,
            ("OPH", None): 1.3,
        },
        packages={
            name: PackageConfig(
                required_tests=frozenset(route),
                fixed_route=route,
                hard_precedence=frozenset(),
            )
            for name, route in routes.items()
        },
        package_probabilities={"P1": 0.40, "P2": 0.35, "P3": 0.25},
        sex_probabilities={"M": 0.5, "F": 0.5},
        arrival_rate_per_hour=arrival_rate_per_hour,
        service_cv=0.2,
        admission_horizon_minutes=480.0,
        entry_travel_minutes=0.0,
        inter_station_travel_minutes=1.0,
    )

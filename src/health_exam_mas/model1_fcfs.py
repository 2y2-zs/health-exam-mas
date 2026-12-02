"""Run one Model 1 day using the coordinated FCFS baseline."""

from dataclasses import dataclass
from math import isfinite

import simpy

from .model0 import ENTRY_LOCATION, EventLog, PatientAgent
from .model0_coordinator import MultiStationCoordinator, ScheduledArrival
from .model0_station import CoordinatedStation
from .model1_config import Model1Config
from .model1_inputs import DayInputs


@dataclass(kw_only=True)
class Model1Patient(PatientAgent):
    """Registration attributes alongside the inherited live visit state."""

    registered_at: float
    sex: str


def run_model1_fcfs(
    config: Model1Config,
    day_inputs: DayInputs,
    *,
    run_id: str = "MODEL1_FCFS",
) -> EventLog:
    """Replay a day in a fresh environment and return the append-order trace."""
    if config.entry_travel_minutes != 0.0:
        raise ValueError("Model 1 FCFS requires zero entry travel time")
    inter_station = config.inter_station_travel_minutes
    if not isfinite(inter_station) or inter_station <= 0.0:
        raise ValueError("Inter-station travel time must be finite and positive")

    env = simpy.Environment()
    log = EventLog(run_id)
    stations = {
        station_id: CoordinatedStation(
            env,
            station_id,
            capacity=capacity,
            service_duration_for=day_inputs.service_minutes.__getitem__,
        )
        for station_id, capacity in config.station_capacities.items()
    }
    travel_times = {
        (origin, destination): inter_station
        for origin in stations
        for destination in stations
        if origin != destination
    }
    travel_times.update(
        {(ENTRY_LOCATION, station): config.entry_travel_minutes for station in stations}
    )
    coordinator = MultiStationCoordinator(
        env,
        stations,
        log,
        intake_cutoff=config.admission_horizon_minutes,
        travel_times=travel_times,
    )

    for arrival in day_inputs.arrivals:
        package = arrival.resolve_package(config)
        patient = Model1Patient(
            arrival.patient_id, arrival.patient_rank, package,
            registered_at=arrival.at, sex=arrival.sex,
        )
        coordinator.register_arrival(ScheduledArrival(at=arrival.at, patient=patient))
        if arrival.at <= config.admission_horizon_minutes:
            for station_id in sorted(package.required_tests):
                visit = (arrival.patient_id, station_id)
                minutes = day_inputs.service_minutes.get(visit)
                if minutes is None or not isfinite(minutes) or minutes <= 0.0:
                    raise ValueError(f"Expected a finite positive service duration for {visit!r}")

    env.run(until=env.process(coordinator.run()))
    return log

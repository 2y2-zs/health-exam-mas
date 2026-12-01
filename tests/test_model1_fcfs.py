from collections import Counter

import pytest

from health_exam_mas.model1_config import default_model1_config
from health_exam_mas.model1_fcfs import run_model1_fcfs
from health_exam_mas.model1_inputs import ArrivalInput, DayInputs, generate_day_inputs


def test_six_station_fcfs_respects_capacity_ties_cutoff_and_drain():
    config = default_model1_config()
    route = config.packages["P3"].fixed_route
    arrivals = tuple(ArrivalInput(f"p{rank}", 480.0, rank, "P3", "F") for rank in (4, 3, 2, 1))
    durations = {(patient.patient_id, station): 1.0 for patient in arrivals for station in route}
    day = DayInputs((*arrivals, ArrivalInput("late", 480.25, 5, "P3", "M")), durations)

    trace = run_model1_fcfs(config, day).records

    assert [(e.event_type, e.sim_time) for e in trace if e.patient_id == "late"] == [
        ("ARRIVAL_REJECTED", 480.25),
    ]
    bd_starts = [e for e in trace if e.station_id == "BD" and e.event_type == "SERVICE_START"]
    assert [(e.patient_id, e.sim_time) for e in bd_starts] == [
        ("p1", 480.0), ("p2", 480.0), ("p3", 480.0), ("p4", 481.0),
    ]
    p1_starts = [e for e in trace if e.patient_id == "p1" and e.event_type == "SERVICE_START"]
    assert [e.station_id for e in p1_starts] == list(route)
    assert [e.sim_time for e in p1_starts] == [480.0, 482.0, 484.0, 486.0, 488.0, 490.0]
    departures = {e.patient_id: e.sim_time for e in trace if e.event_type == "DEPARTURE"}
    assert departures.keys() == {p.patient_id for p in arrivals}
    assert departures["p1"] == 491.0
    assert trace[-1].event_type == "DEPARTURE"


def test_fractional_arrivals_are_committed_at_their_exact_times():
    config = default_model1_config()
    arrivals = (ArrivalInput("p1", 0.03, 1, "P1", "M"), ArrivalInput("p2", 0.29, 2, "P1", "F"))
    durations = {
        (patient.patient_id, station): 1.0
        for patient in arrivals
        for station in config.packages[patient.package_name].required_tests
    }

    trace = run_model1_fcfs(config, DayInputs(arrivals, durations)).records

    assert [e.sim_time for e in trace if e.event_type == "ARRIVAL"] == [0.03, 0.29]


def test_seeded_day_replays_and_uses_each_recorded_service_duration():
    config = default_model1_config()
    day = generate_day_inputs(config, seed=42)

    trace = run_model1_fcfs(config, day).records

    assert trace == run_model1_fcfs(config, day).records
    starts = {}
    completed = Counter()
    released = Counter()
    departed = Counter()
    for event in trace:
        visit = (event.patient_id, event.station_id)
        if event.event_type == "SERVICE_START":
            assert visit not in starts
            starts[visit] = event.sim_time
        elif event.event_type == "SERVICE_END":
            assert event.sim_time == starts[visit] + day.service_minutes[visit]
            completed[visit] += 1
        elif event.event_type == "RESOURCE_RELEASE":
            released[visit] += 1
        elif event.event_type == "DEPARTURE":
            departed[event.patient_id] += 1

    assert {station for _, station in starts} == config.station_capacities.keys()
    assert starts.keys() == day.service_minutes.keys()
    assert completed == released == Counter(day.service_minutes.keys())
    assert departed == Counter(arrival.patient_id for arrival in day.arrivals)


@pytest.mark.parametrize("invalid_minutes", [None, 0.0, float("inf")])
def test_admitted_visit_requires_a_valid_precomputed_duration(invalid_minutes):
    config = default_model1_config()
    patient = ArrivalInput("p1", 1.0, 1, "P1", "M")
    durations = {("p1", station): 1.0 for station in config.packages["P1"].required_tests}
    if invalid_minutes is None:
        del durations["p1", "ECG"]
    else:
        durations["p1", "ECG"] = invalid_minutes

    with pytest.raises(ValueError, match="finite positive service duration for .*ECG"):
        run_model1_fcfs(config, DayInputs((patient,), durations))

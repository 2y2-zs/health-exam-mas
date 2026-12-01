from dataclasses import replace

import pytest
from health_exam_mas.model1_analysis import analyse_day
from health_exam_mas.model1_config import default_model1_config
from health_exam_mas.model1_fcfs import run_model1_fcfs
from health_exam_mas.model1_inputs import ArrivalInput, DayInputs


def two_patients(cutoff=3.5):
    base = default_model1_config()
    cfg = replace(base, admission_horizon_minutes=cutoff,
                  station_capacities={**base.station_capacities, "BD": 1})
    arrivals = tuple(ArrivalInput(p, at, rank, "P1", "F")
                     for p, at, rank in [("p2", 0, 2), ("p1", 0, 1), ("late", cutoff+1, 3)])
    durations = {(p, s): 2. if s == "BD" else 1. for p in ("p1", "p2")
                 for s in cfg.packages["P1"].fixed_route}
    inputs = DayInputs(arrivals, durations)
    return cfg, inputs, run_model1_fcfs(cfg, inputs).records


def test_hand_computed_patient_metrics_and_clipped_busy_time():
    cfg, inputs, records = two_patients()
    day, patients = analyse_day(records, cfg, inputs)
    assert day["admitted"] == 2 and day["released_visits"] == 8
    assert {p["patient_id"]: (p["total_wait_min"], p["cycle_min"]) for p in patients} == {
        "p1": (0., 8.), "p2": (2., 10.)}
    assert day["mean_total_wait_min"] == 1. and day["mean_cycle_min"] == 9.
    assert day["p95_total_wait_min"] == pytest.approx(1.9)
    assert day["patients_remaining_at_cutoff"] == 2 and day["clearance_min"] == 6.5
    assert day["util_BD_pct"] == 100.
    assert day["util_ECG_pct"] == pytest.approx(100 * .5 / (2 * 3.5))
    assert all(day[f"util_{s}_pct"] == 0 for s in ("IM", "OPH", "XR", "US"))


@pytest.mark.parametrize("cutoff,remaining,clearance", [(8, 1, 2.), (12, 0, 0.)])
def test_cutoff_after_all_events_at_that_time(cutoff, remaining, clearance):
    cfg, inputs, records = two_patients(cutoff)
    day, _ = analyse_day(records, cfg, inputs)
    assert (day["patients_remaining_at_cutoff"], day["clearance_min"]) == (remaining, clearance)


@pytest.mark.parametrize("event,field,value", [
    ("SERVICE_START", "patient_id", "p2"),
    ("RESOURCE_RELEASE", "resource_token_or_server_id", "wrong-owner"),
    ("ROUTE_DECISION", "chosen_station", "US"),
    ("TRAVEL_END", "phase", 0),
    ("SERVICE_END", "new_state", "FINISHED"),
])
def test_invariant_checker_rejects_corrupted_trace(event, field, value):
    cfg, inputs, records = two_patients()
    idx = next(i for i,e in enumerate(records) if e.event_type == event)
    records[idx] = replace(records[idx], **{field: value})
    with pytest.raises(ValueError):
        analyse_day(records, cfg, inputs)

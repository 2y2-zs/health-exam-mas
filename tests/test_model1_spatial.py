"""Stage 3 E1 software checks using the production FCFS runner and trace audit."""
import json
from dataclasses import asdict, replace
from hashlib import sha256

import pytest
from scipy.special import gammainc

from health_exam_mas.model0 import ENTRY_LOCATION
from health_exam_mas.model1_analysis import analyse_day
from health_exam_mas.model1_config import default_model1_config
from health_exam_mas.model1_fcfs import run_model1_fcfs
from health_exam_mas.model1_spatial import T0, T1, Stage3DayInputs, TravelMatrix, generate_stage3_day_inputs
from health_exam_mas.model1_stochastic import CentreInputs, Stage2DayInputs, generate_stage2_day_inputs
from health_exam_mas.model1_v11 import PUBLIC_ROUTE, PatientRouteRules, V11Arrival, V11DayInputs


# Independently transcribed Table 11 in hundredths of a minute, row = origin.
TABLE = [
    [0, 47, 34, 48, 9, 50], [44, 0, 13, 5, 22, 20], [31, 13, 0, 14, 22, 16],
    [45, 5, 14, 0, 36, 17], [9, 25, 25, 39, 0, 40], [47, 20, 16, 17, 37, 0],
]
STATIONS = ("BD", "ECG", "IM", "OPH", "XR", "US")


def rows():
    return {s: dict(row) for s, row in T1.minutes.items()}


def test_every_directed_matrix_cell():
    for i, origin in enumerate(STATIONS):
        for j, destination in enumerate(STATIONS):
            assert T1.minutes[origin][destination] == TABLE[i][j] / 100
            assert T0.minutes[origin][destination] == (0 if i == j else 1)
    assert T1.minutes["BD"]["ECG"] == .47 and T1.minutes["ECG"]["BD"] == .44


@pytest.mark.parametrize("change", [
    lambda m: m.pop("US"), lambda m: m.update(NEW=m["BD"]),
    lambda m: m["BD"].pop("XR"), lambda m: m["ECG"].update(NEW=1),
    lambda m: m["OPH"].update(OPH=.1), lambda m: m["IM"].update(BD=-1),
    lambda m: m["US"].update(XR=float("nan")), lambda m: m["US"].update(XR=float("inf")),
    lambda m: m["US"].update(XR=True), lambda m: m["US"].update(XR="0.37"),
])
def test_invalid_matrix(change):
    matrix = rows()
    change(matrix)
    with pytest.raises(ValueError):
        TravelMatrix("T1", "fixture", matrix)


def fixture(routes, at, *, travel=T1, durations=None, mode="R2"):
    """Prescribe service minutes; retain compatible quantiles for JSON replay."""
    cfg = default_model1_config()
    rules = PatientRouteRules(mode=mode)
    patients, minutes, quantiles = [], {}, {}
    for rank, route in enumerate(routes, start=1):
        pid = f"p{rank}"
        patient = V11Arrival(pid, rank, at, 0 if "XR" in route else .99,
                             0 if "US" in route else .99, .75, rules, tuple(route))
        patients.append(patient)
        for station in route:
            mean = cfg.service_mean_minutes(station, patient.sex)
            x = (durations or {}).get((pid, station), mean)
            minutes[pid, station] = x
            quantiles[pid, station] = float(gammainc(25, x / (mean * .04)))
    base = Stage2DayInputs(tuple(patients), minutes, 7, rules, CentreInputs.capture(cfg, {}),
                           "A0", (at / 480,) * len(patients), quantiles)
    return Stage3DayInputs.from_stage2(base, travel)


def test_single_male_reference_entire_event_path():
    day = fixture([STATIONS], 475, mode="R0")
    restored = V11DayInputs.from_json(day.to_json())
    events = run_model1_fcfs(day_inputs=restored).records
    assert events == run_model1_fcfs(day_inputs=day).records
    # Independent hand timeline: travel start, arrival at station, release.
    expected = [(475, 475, 475.80), (475.80, 476.27, 479.27), (479.27, 479.40, 480.65),
                (480.65, 480.79, 482.09), (482.09, 482.45, 483.45), (483.45, 483.85, 491.17)]
    for station, (begin, arrive, release) in zip(STATIONS, expected, strict=True):
        visit = [e for e in events if e.station_id == station]
        assert [e.event_type for e in visit] == [
            "TRAVEL_START", "TRAVEL_END", "QUEUE_ENTRY", "SERVICE_START", "SERVICE_END", "RESOURCE_RELEASE"]
        assert [e.sim_time for e in visit] == pytest.approx([begin, arrive, arrive, arrive, release, release],
                                                           abs=1e-10, rel=0)
    assert events[-1].event_type == "DEPARTURE"
    daily, (patient,) = analyse_day(events, None, day)
    assert [patient[k] for k in ("service_min", "travel_min", "total_wait_min", "cycle_min",
                                 "departure_min")] == pytest.approx([14.67, 1.50, 0, 16.17, 491.17])
    assert daily["patients_remaining_at_cutoff"] == 1
    assert daily["clearance_min"] == pytest.approx(11.17)
    assert daily["released_visits"] == 6


def test_shortcut_and_travel_across_cutoff():
    route = ("BD", "ECG", "IM", "OPH", "US")
    day = fixture([route], 479, mode="R0")
    events = run_model1_fcfs(day_inputs=day).records
    daily, _ = analyse_day(events, None, day)
    legs = day.travel_paths["p1"]
    assert legs[-1] == ("OPH", "US", .17)
    assert not any(e.station_id == "XR" for e in events)
    for station, start, end in [("ECG", 479.8, 480.27), ("US", 486.09, 486.26)]:
        trip = [e for e in events if e.station_id == station and e.event_type.startswith("TRAVEL_")]
        assert [e.sim_time for e in trip] == pytest.approx([start, end], abs=1e-10, rel=0)
    assert daily["patients_remaining_at_cutoff"] == 1 and events[-1].event_type == "DEPARTURE"


@pytest.mark.parametrize("zero", [False, True])
def test_release_travel_and_fcfs_merge_at_same_time(zero):
    matrix = rows()
    if zero:
        matrix["BD"]["ECG"] = 0
    travel = TravelMatrix("T1", "synthetic-coincident-stations", matrix) if zero else T1
    core = STATIONS[:4]
    ecg_first = ("ECG", "BD", "IM", "OPH")
    leg = travel.minutes["BD"]["ECG"]
    day = fixture([core, core, ecg_first, ecg_first], 60, travel=travel, durations={
        ("p1", "BD"): 1., ("p2", "BD"): 1., ("p3", "ECG"): 1. + leg, ("p4", "ECG"): 5.})
    events = run_model1_fcfs(day_inputs=day).records
    analyse_day(events, None, day)
    bucket = [e for e in events if e.sim_time == 61 + leg and e.station_id == "ECG"]
    assert [(e.event_type, e.patient_id) for e in bucket if e.event_type != "TRAVEL_START"] == [
        ("SERVICE_END", "p3"), ("RESOURCE_RELEASE", "p3"), ("TRAVEL_END", "p1"), ("TRAVEL_END", "p2"),
        ("QUEUE_ENTRY", "p1"), ("QUEUE_ENTRY", "p2"), ("SERVICE_START", "p1")]
    assert V11DayInputs.from_json(day.to_json()) == day


@pytest.mark.parametrize("mode", ["R0", "R1", "R2"])
def test_every_executed_leg_and_replay(mode):
    cfg = default_model1_config(arrival_rate_per_hour=4)
    day = generate_stage3_day_inputs(cfg, 9, rules=PatientRouteRules(mode=mode))
    restored = V11DayInputs.from_json(day.to_json())
    events = run_model1_fcfs(day_inputs=restored).records
    assert events == run_model1_fcfs(cfg, day).records
    paths = day.travel_paths
    assert day.arrivals
    for patient in day.arrivals:
        starts = [e for e in events if e.patient_id == patient.patient_id and e.event_type == "TRAVEL_START"]
        ends = [e for e in events if e.patient_id == patient.patient_id and e.event_type == "TRAVEL_END"]
        origin = ENTRY_LOCATION
        for start, end, leg in zip(starts, ends, paths[patient.patient_id], strict=True):
            dest = end.station_id
            x = 0 if origin == ENTRY_LOCATION else TABLE[STATIONS.index(origin)][STATIONS.index(dest)] / 100
            assert leg == (origin, dest, x) and start.station_id == dest
            assert end.sim_time == start.sim_time + x
            origin = dest
    daily, _ = analyse_day(events, cfg, restored)
    assert daily["admitted"] == len(day.arrivals)


def test_matched_spatial_treatments():
    cfg = default_model1_config(arrival_rate_per_hour=8)
    ref = generate_stage3_day_inputs(cfg, 7)
    t0 = generate_stage3_day_inputs(cfg, 7, travel=T0)
    assert ref.travel == T1 and ref.travel_paths != t0.travel_paths
    assert replace(t0, travel=T1) == ref
    old = generate_stage2_day_inputs(cfg, 7)
    assert run_model1_fcfs(day_inputs=t0).records == run_model1_fcfs(cfg, old).records
    for options in ({"profile":"A1"}, {"profile":"A2"}, {"station_cvs":{"US":.4}}):
        assert generate_stage3_day_inputs(cfg, 7, **options).travel_paths == ref.travel_paths
    for rules in (PatientRouteRules(mode="R2"), PatientRouteRules(us_probability=1.)):
        other = generate_stage3_day_inputs(cfg, 7, rules=rules)
        changed = []
        for p, q in zip(ref.arrivals, other.arrivals, strict=True):
            assert p.patient_id == q.patient_id
            changed.append(p.route != q.route)
            assert (ref.travel_paths[p.patient_id] != other.travel_paths[q.patient_id]) == changed[-1]
        assert any(changed)


@pytest.mark.parametrize("stage", [2, 3])
def test_replay_rejects_external_centre_conflict(stage):
    cfg = default_model1_config(arrival_rate_per_hour=0)
    generator = generate_stage2_day_inputs if stage == 2 else generate_stage3_day_inputs
    day = V11DayInputs.from_json(generator(cfg, 7).to_json())
    assert run_model1_fcfs(day_inputs=day).records == []
    for changed in (replace(cfg, station_capacities={**cfg.station_capacities, "ECG":3}),
                    replace(cfg, inter_station_travel_minutes=2.), replace(cfg, arrival_rate_per_hour=35)):
        with pytest.raises(ValueError, match="conflicts"):
            run_model1_fcfs(changed, day)


def test_json_rejects_matrix_or_path_conflict():
    day = fixture([STATIONS], 475)
    record = json.loads(day.to_json())
    record["travel"]["minutes"]["BD"]["ECG"] = .44
    with pytest.raises(ValueError, match="P11"):
        V11DayInputs.from_json(json.dumps(record))
    record["travel"]["version"] = "custom-reversed-BD-ECG"
    with pytest.raises(ValueError, match="paths conflict"):
        V11DayInputs.from_json(json.dumps(record))
    with pytest.raises(ValueError, match="T0"):
        TravelMatrix("T0", T0.version, rows())


def test_stage2_input_and_event_fingerprints():
    cfg = default_model1_config()
    day = generate_stage2_day_inputs(cfg, 7)
    # Captured at 8dd5cc7 before the spatial integration.
    assert sha256(day.to_json().encode()).hexdigest() == (
        "007da5038557b4c7e6feffc8c49610c821f8fbfb7ab970a88aa7a85f6aeaa9c4")
    replay = V11DayInputs.from_json(day.to_json())
    events = run_model1_fcfs(day_inputs=replay).records
    signature = json.dumps([asdict(e) for e in events], sort_keys=True).encode()
    assert len(events) == 13247
    assert sha256(signature).hexdigest() == "95634f791128ed8ef9a11381b72ee74ec2c3ffaa945ecd8809169c53a3fdd5c4"

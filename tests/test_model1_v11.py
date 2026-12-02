"""E1 checks for patient and route inputs. All predecessor fixtures are synthetic."""

import csv
from collections import Counter, defaultdict
from dataclasses import replace
from itertools import permutations
from math import sqrt
from pathlib import Path

import pytest

from health_exam_mas.model1_analysis import analyse_day
from health_exam_mas.model1_config import default_model1_config
from health_exam_mas.model1_fcfs import run_model1_fcfs
from health_exam_mas.model1_inputs import generate_day_inputs
from health_exam_mas.model1_v11 import (
    CORE, PUBLIC_ROUTE, PatientRouteRules, V11Arrival, V11DayInputs, generate_v11_day_inputs,
)


@pytest.mark.parametrize("xr, us, label, extra", [
    (0.6, 0.25, "Core", ()),
    (0.599, 0.25, "Core + XR", ("XR",)),
    (0.6, 0.249, "Core + US", ("US",)),
    (0.599, 0.249, "Core + XR + US", ("XR", "US")),
])
def test_marks_at_threshold_and_required_set(xr, us, label, extra):
    route = CORE + extra
    patient = V11Arrival("p1", 1, 0, xr, us, 0.5, PatientRouteRules(mode="R0"), route)
    package = patient.resolve_package(default_model1_config())
    assert patient.package_name == label
    assert patient.sex == "M"
    assert package.required_tests == frozenset(route)
    assert package.fixed_route == route


@pytest.mark.parametrize("kwargs, message", [
    ({"xr_probability": -0.1}, "probabilities"),
    ({"us_probability": float("nan")}, "probabilities"),
    ({"mode": "R3"}, "mode"),
    ({"predecessors": {("BD", "NEW")}}, "endpoint"),
    ({"predecessors": {("XR", "ECG")}}, "Unresolved"),
    ({"predecessors": {("IM", "ECG"), ("ECG", "IM")}}, "Cycle"),
    ({"predecessors": {("BD", "BD")}}, "Cycle"),
    ({"predecessors": {("IM", "BD")}}, "BD to be eligible"),
    ({"mode": "R0", "predecessors": {("OPH", "ECG")}}, "public order"),
])
def test_invalid_rules_rejected_before_drawing_a_day(kwargs, message):
    with pytest.raises(ValueError, match=message):
        PatientRouteRules(**kwargs)


@pytest.mark.parametrize("mode, route, reason", [
    ("R0", ("BD", "IM", "ECG", "OPH"), "public order"),
    ("R1", ("ECG", "BD", "IM", "OPH"), "begin with BD"),
    ("R2", ("BD", "ECG", "IM", "IM"), "permutation"),
    ("R2", ("BD", "ECG", "IM"), "permutation"),
    ("R2", ("BD", "ECG", "IM", "OPH", "XR"), "permutation"),
    ("R2", ("IM", "ECG", "BD", "OPH"), "violates precedence"),
])
def test_runner_rejects_invalid_supplied_routes(mode, route, reason):
    rules = PatientRouteRules(mode=mode, predecessors={("BD", "IM")})
    p = V11Arrival("p1", 1, 0, 0.9, 0.9, 0, rules, route)
    day = V11DayInputs((p,), {("p1", s): 1 for s in CORE}, 1, rules)
    with pytest.raises(ValueError, match=reason):
        run_model1_fcfs(default_model1_config(), day)


def test_seeded_input_frequencies_and_conditional_us_means():
    # Input-only diagnostic: fixed seeds and five theoretical SEs per estimate.
    cfg = default_model1_config()
    packages = Counter()
    sexes = Counter()
    us_durations = defaultdict(list)
    for seed in range(16):
        day = generate_v11_day_inputs(cfg, seed)
        for p in day.arrivals:
            packages[p.package_name] += 1
            sexes[p.sex] += 1
            if p.needs_us:
                us_durations[p.sex].append(day.service_minutes[p.patient_id, "US"])
    n = packages.total()
    shares = {"Core": .30, "Core + XR": .45, "Core + US": .10, "Core + XR + US": .15}
    for count, prob in [
        *((packages[label], prob) for label, prob in shares.items()),
        (packages["Core + XR"] + packages["Core + XR + US"], .60),
        (packages["Core + US"] + packages["Core + XR + US"], .25),
        (sexes["F"], .50),
    ]:
        assert abs(count - n * prob) <= 5 * sqrt(n * prob * (1 - prob))
    for sex, mean in [("F", 11.37), ("M", 7.32)]:
        values = us_durations[sex]
        assert abs(sum(values) / len(values) - mean) <= 5 * mean * .2 / sqrt(len(values))


@pytest.mark.parametrize("mode", ["R1", "R2"])
def test_unconstrained_core_permutation_distribution(mode):
    cfg = default_model1_config()
    rules = PatientRouteRules(mode=mode, xr_probability=0, us_probability=0)
    counts = Counter()
    for seed in range(8):
        counts.update(p.route for p in generate_v11_day_inputs(cfg, seed, rules).arrivals)
    expected = ({("BD",) + tail for tail in permutations(CORE[1:])}
                if mode == "R1" else set(permutations(CORE)))
    assert counts.keys() == expected
    prob = 1 / len(expected)
    n = counts.total()
    assert all(abs(count - n * prob) <= 5 * sqrt(n * prob * (1-prob))
               for count in counts.values())


@pytest.mark.parametrize("mode", ["R0", "R1", "R2"])
def test_each_precomputed_route_replays_and_drains(mode):
    cfg = replace(default_model1_config(), admission_horizon_minutes=60)
    rules = PatientRouteRules(mode=mode, predecessors={("ECG", "OPH"), ("BD", "XR")})
    day = generate_v11_day_inputs(cfg, 7, rules)
    trace = run_model1_fcfs(cfg, day).records
    daily, patients = analyse_day(trace, cfg, day)
    assert daily["admitted"] == len(patients) == len(day.arrivals) > 0
    assert daily["released_visits"] == len(day.service_minutes)
    assert {row["package"] for row in patients} == {p.package_name for p in day.arrivals}
    for p in day.arrivals:
        required = set(CORE)
        if p.xr_mark < .60:
            required.add("XR")
        if p.us_mark < .25:
            required.add("US")
        assert set(p.route) == required and len(p.route) == len(required)
        assert p.route.index("ECG") < p.route.index("OPH")
        if "XR" in required:
            assert p.route.index("BD") < p.route.index("XR")
        if mode == "R0":
            assert p.route == tuple(s for s in PUBLIC_ROUTE if s in required)
        if mode == "R1":
            assert p.route[0] == "BD"
    regenerated = generate_v11_day_inputs(cfg, 7, rules)
    assert day == regenerated
    assert regenerated.to_json() == day.to_json()
    restored = V11DayInputs.from_json(day.to_json())
    assert restored == day
    assert trace == run_model1_fcfs(cfg, restored).records


def test_matching_across_route_and_uptake_changes():
    cfg = default_model1_config()
    baseline = generate_v11_day_inputs(cfg, 7)
    assert baseline.rules.mode == "R1"
    for rank, patient in enumerate(baseline.arrivals, start=1):
        assert (patient.patient_id, patient.patient_rank) == (f"p{rank}", rank)
    reversed_stations = dict(reversed(cfg.station_capacities.items()))
    assert generate_v11_day_inputs(replace(cfg, station_capacities=reversed_stations), 7) == baseline
    for rules in (PatientRouteRules(mode="R2"), PatientRouteRules(xr_probability=0, us_probability=1)):
        changed = generate_v11_day_inputs(cfg, 7, rules)
        for a, b in zip(baseline.arrivals, changed.arrivals, strict=True):
            assert (a.patient_id, a.patient_rank, a.at, a.xr_mark, a.us_mark, a.sex_mark) == (
                b.patient_id, b.patient_rank, b.at, b.xr_mark, b.us_mark, b.sex_mark)
        common = baseline.service_minutes.keys() & changed.service_minutes.keys()
        assert all(baseline.service_minutes[k] == changed.service_minutes[k] for k in common)
        if rules.mode == "R2":
            assert changed.service_minutes == baseline.service_minutes
            assert any(a.route != b.route for a, b in zip(baseline.arrivals, changed.arrivals))
        else:
            assert {p.package_name for p in changed.arrivals} == {"Core + US"}
    assert generate_v11_day_inputs(cfg, 7) == baseline
    assert generate_v11_day_inputs(cfg, 8) != baseline


def test_cutoff_tie_and_empty_day():
    cfg = default_model1_config()
    rules = PatientRouteRules(mode="R0")
    patients = tuple(V11Arrival(f"p{i}", i, 480 if i <= 4 else 481, .9, .9, .1, rules, CORE)
                     for i in (5, 4, 3, 2, 1))
    day = V11DayInputs(patients, {(p.patient_id, s): 1 for p in patients for s in CORE}, 1, rules)
    records = run_model1_fcfs(cfg, day).records
    daily, _ = analyse_day(records, cfg, day)
    assert daily["patients_remaining_at_cutoff"] == daily["admitted"] == 4
    assert [(e.patient_id, e.sim_time) for e in records
            if e.event_type == "SERVICE_START" and e.station_id == "BD"] == [
                ("p1", 480), ("p2", 480), ("p3", 480), ("p4", 481)]
    empty = V11DayInputs((), {}, 1, rules)
    assert run_model1_fcfs(cfg, empty).records == []


def test_v10_day_matches_archived_daily_row():
    path = Path(__file__).resolve().parents[1] / "experiments/model1_fcfs/daily.csv"
    with path.open(newline="") as f:
        archived = next(r for r in csv.DictReader(f) if (r["rate_per_hour"], r["seed"]) == ("35", "7"))
    cfg = default_model1_config()
    day = generate_day_inputs(cfg, 7)
    metrics, _ = analyse_day(run_model1_fcfs(cfg, day).records, cfg, day)
    assert metrics.keys() == archived.keys() - {"rate_per_hour", "seed"}
    for key, value in metrics.items():
        assert value == pytest.approx(float(archived[key]), rel=1e-12, abs=1e-12)

"""Deterministic fixtures for the daily estimators, integrals and replication unit."""
import csv
import json
from dataclasses import replace
from pathlib import Path

import pytest

from health_exam_mas.model1_analysis import analyse_day, analyse_performance
from health_exam_mas.model1_config import default_model1_config
from health_exam_mas.model1_fcfs import run_model1_fcfs
from health_exam_mas.model1_inputs import generate_day_inputs
from health_exam_mas.model1_replications import paired_comparison, summarise_replications
from health_exam_mas.model1_spatial import T0, generate_stage3_day_inputs
from test_model1_spatial import STATIONS, fixture


def report(inputs, scenario="fixture"):
    events = run_model1_fcfs(day_inputs=inputs).records
    return analyse_performance(iter(events), inputs, scenario_id=scenario)


def select(rows, **fields):
    match, = (r for r in rows if all(r[k] == v for k, v in fields.items()))
    return match


def near(observed, expected):
    assert observed == pytest.approx(expected, abs=1e-9, rel=1e-12)


def test_reference_conservation_and_provenance():
    inputs = fixture([STATIONS], 475, mode="R0")
    out = report(inputs)
    sys, = out["system"]
    p, = out["patients"]
    assert p["planned_route"] == STATIONS and p["sex"] == "M" and p["package"] == "Core + XR + US"
    assert sys["completed"] == sys["admitted"] == 1
    for metric, target in {"mean_cycle_min":16.17, "mean_total_service_min":14.67, "mean_total_travel_min":1.5,
                           "mean_total_wait_min":0, "p95_total_wait_min":0, "population_patient_min":16.17,
                           "patients_remaining_at_cutoff":1, "clearance_min":11.17, "makespan_min":16.17,
                           "after_cutoff_busy_esu_min":10.27}.items():
        near(sys[metric], target)
    near(sum(r["busy_esu_min"] for r in out["stations"]), 4.40)
    near(sum(r["full_busy_esu_min"] for r in out["stations"]), 14.67)
    assert len(out["visits"]) == 6 and len(out["hourly_stations"]) == 54
    for rows in out.values():
        assert all(r["scenario_id"] == "fixture" and r["replicate_key"] == 7
                   and (r["config_id"], r["input_id"]) == (sys["config_id"], sys["input_id"]) for r in rows)
    json.dumps(out, allow_nan=False)
    assert out == report(inputs.from_json(inputs.to_json()))
    with pytest.raises(ValueError, match="replicate key"):
        analyse_performance([], inputs, scenario_id="fixture", replicate_key=999)
    for r in out["packages"]:
        if r["package"] == p["package"]:
            near(r["mean_cycle_min"], 16.17)
        else:
            assert r["patient_count"] == 0 and r["mean_total_wait_min"] is None and r["p95_total_wait_min"] is None


def test_parallel_fcfs_cross_hour_and_persistent_max():
    # Three BD servers. Five simultaneous arrivals at 59, two wait until 61.
    out = report(fixture([STATIONS[:4]]*5, 59, durations={(f"p{i}", "BD"):2 for i in range(1,6)}))
    bd = select(out["stations"], station_id="BD")
    near([bd[k] for k in ("busy_esu_min", "queue_patient_min", "mean_queue_length", "max_queue_length",
                           "mean_station_wait_min", "p95_station_wait_min", "utilisation_pct")],
         [10,4,4/480,2,.8,2,100*10/(3*480)])
    first = select(out["hourly_stations"], station_id="BD", period="hour_1")
    second = select(out["hourly_stations"], station_id="BD", period="hour_2")
    for row, busy, entries in [(first,3,5), (second,7,0)]:
        near([row[k] for k in ("busy_esu_min","queue_patient_min","mean_queue_length","max_queue_length",
                                "utilisation_pct","queue_entries")], [busy,2,2/60,2,100*busy/180,entries])
    near(first["mean_station_wait_min"], .8)
    assert second["mean_station_wait_min"] is None
    visit = select(out["visits"], station_id="BD", patient_id="p5")
    near([visit[k] for k in ("queue_entry_min","service_start_min","service_end_min","station_wait_min")],
         [59,61,63,2])
    intervals = out["intervals"]
    assert all(r["end_min"] > r["start_min"] for r in intervals)
    assert all(a["end_min"] == b["start_min"] for a,b in zip(intervals, intervals[1:]))
    row = next(r for r in intervals if r["start_min"] <= 60 < r["end_min"])
    assert (row["patients_in_centre"], row["busy_BD"], row["queue_BD"]) == (5,3,2)
    near(sum(r["full_queue_patient_min"] for r in out["stations"]),
         sum(p["total_wait_min"] for p in out["patients"]))
    # Unvisited stations have zero utilisation and undefined waiting averages.
    us = select(out["stations"], station_id="US")
    assert us["completed_visits"] == us["utilisation_pct"] == 0 and us["mean_station_wait_min"] is None


def test_hour_and_cutoff_entry_cohorts():
    # T0 plus a one-minute BD service puts all three ECG entries exactly on the boundary.
    for at, period in [(58, "hour_2"), (478, "after_cutoff")]:
        out = report(fixture([STATIONS[:4]]*3, at, travel=T0, durations={(f"p{i}", "BD"):1 for i in range(1,4)}))
        row = select(out["hourly_stations"], station_id="ECG", period=period)
        assert row["queue_entries"] == 3
        near([row["mean_station_wait_min"], row["p95_station_wait_min"]], [1,2.7])
    sys, = out["system"]
    near([sys[k] for k in ("patients_remaining_at_cutoff","after_cutoff_busy_esu_min","clearance_min","makespan_min")],
         [3,16.65,10.55,12.55])
    ecg = select(out["stations"], station_id="ECG")
    assert ecg["busy_esu_min"] == ecg["max_queue_length"] == 0
    assert row["max_queue_length"] == 1
    near(row["queue_patient_min"], 3)


def test_queue_and_parallel_services_straddle_cutoff():
    out = report(fixture([STATIONS[:4]]*5, 479, durations={(f"p{i}", "BD"):2 for i in range(1,6)}))
    bd = select(out["stations"], station_id="BD")
    before = select(out["hourly_stations"], station_id="BD", period="hour_8")
    after = select(out["hourly_stations"], station_id="BD", period="after_cutoff")
    near([bd["busy_esu_min"], bd["after_cutoff_busy_esu_min"], bd["queue_patient_min"]], [3,7,2])
    near([before["queue_entries"],before["sum_station_wait_min"], after["queue_entries"],after["queue_patient_min"]],
         [5,4,0,2])
    assert after["mean_station_wait_min"] is None and out["system"][0]["patients_remaining_at_cutoff"] == 5


def test_cutoff_during_travel():
    out = report(fixture([STATIONS[:4]], 479, mode="R0"))
    r = next(r for r in out["intervals"] if r["start_min"] < 480 < r["end_min"])
    assert r["patients_in_centre"] == out["system"][0]["patients_remaining_at_cutoff"] == 1
    assert all(r[f"busy_{s}"] == r[f"queue_{s}"] == 0 for s in STATIONS)


def test_empty_day_and_unavailable_estimators():
    inputs = generate_stage3_day_inputs(default_model1_config(arrival_rate_per_hour=0), 8)
    out = report(inputs)
    sys, = out["system"]
    assert sys["makespan_min"] == sys["clearance_min"] == sys["after_cutoff_busy_esu_min"] == 0
    assert sys["mean_cycle_min"] is None and sys["p95_total_wait_min"] is None
    assert out["patients"] == out["visits"] == []
    assert len(out["packages"]) == 4
    for r in out["stations"]:
        assert r["max_queue_length"] == r["mean_queue_length"] == r["utilisation_pct"] == 0
        assert r["completed_visits"] == 0 and r["p95_station_wait_min"] is None
    tail = select(out["hourly_stations"], station_id="BD", period="after_cutoff")
    assert tail["window_min"] == 0 and tail["utilisation_pct"] is None
    summary = summarise_replications(out["system"], "mean_total_wait_min")
    assert summary["n_days"] == 1 and summary["n_contributing"] == 0
    assert all(summary[k] is None for k in ("mean","sample_sd","ci95_low","ci95_high","half_width","relative_half_width"))


def days(scenario, values):
    return [dict(scenario_id=scenario, config_id=scenario, replicate_key=i, p95_total_wait_min=x)
            for i,x in enumerate(values)]


def test_daily_percentiles_then_equal_day_t_interval():
    # Core patients with positive waits in one day; singleton contributes an equal daily weight.
    many = report(fixture([STATIONS[:4]]*5, 59))
    one = report(replace(fixture([STATIONS[:4]], 59), seed=8))
    waits = sorted(p["total_wait_min"] for p in many["patients"])
    p95 = .2*waits[-2] + .8*waits[-1]  # linear percentile at index 3.8
    near(many["system"][0]["p95_total_wait_min"], p95)
    aggregates = [many["system"][0], one["system"][0]]
    near(summarise_replications(aggregates, "p95_total_wait_min")["mean"], p95/2)
    # Sample [1, 2, 3]: mean 2, sample SD 1, t(0.975,2) = 4.30265273.
    result = summarise_replications(days("A",[1,2,None,3]), "p95_total_wait_min")
    half = 4.30265272975 / (3**.5)
    assert (result["n_days"], result["n_contributing"]) == (4,3)
    near([result[k] for k in ("mean","sample_sd","ci95_low","ci95_high","half_width","relative_half_width")],
         [2,1,2-half,2+half,half,half/2])


def test_paired_daily_differences_and_undefined_precision():
    left, right = days("A",[5,6,7,8]), days("B",[7,10,13,None])
    out = paired_comparison(left, reversed(right), "p95_total_wait_min")
    assert [r["difference"] for r in out["differences"]] == [2,4,6,None]
    s = out["summary"]
    assert (s["n_days"],s["n_contributing"]) == (4,3)
    near([s["mean"],s["sample_sd"],s["half_width"]], [4,2,4.30265272975*2/(3**.5)])
    for values in ([-1,1],[1e-14,2e-14]):
        assert summarise_replications(days("A",values),"p95_total_wait_min")["relative_half_width"] is None
    one = summarise_replications(days("A",[1,None]), "p95_total_wait_min")
    assert one["mean"] == 1 and one["sample_sd"] is None and one["half_width"] is None


@pytest.mark.parametrize("problem", ["duplicate","missing_key","unmatched","same_scenario","metric","stratum","config","nan"])
def test_rejects_invalid_pairs(problem):
    a,b = days("A",[1,2]), days("B",[3,4])
    if problem == "duplicate": b[1]["replicate_key"] = 0
    elif problem == "missing_key": del b[1]["replicate_key"]
    elif problem == "unmatched": b.pop()
    elif problem == "same_scenario": b = a
    elif problem == "metric": b[1].pop("p95_total_wait_min")
    elif problem == "stratum":
        for row in b: row["package"] = "Core"
    elif problem == "config": b[1]["config_id"] = "other"
    elif problem == "nan": b[1]["p95_total_wait_min"] = float("nan")
    with pytest.raises(ValueError):
        paired_comparison(a,b,"p95_total_wait_min")


def test_historical_patient_csv_and_legacy_interface():
    cfg = default_model1_config()
    day = generate_day_inputs(cfg,7)
    trace = run_model1_fcfs(cfg,day).records
    daily, patients = analyse_day(trace,cfg,day)
    path = Path(__file__).resolve().parents[1] / "experiments/model1_fcfs/patients.csv"
    with path.with_name("daily.csv").open(newline="") as f:
        archived = next(r for r in csv.DictReader(f) if (r["rate_per_hour"],r["seed"]) == ("35","7"))
    assert all(str(v) == archived[k] for k,v in daily.items())
    with path.open(newline="") as f:
        saved = [r for r in csv.DictReader(f) if (r["rate_per_hour"],r["seed"]) == ("35","7")]
    assert len(saved) == len(patients) == 285
    for row, historical in zip(patients,saved,strict=True):
        assert list(row) == list(historical)[2:]
        assert all(str(v) == historical[k] for k,v in row.items())
    out = analyse_performance(trace,day,scenario_id="historical",replicate_key=7,cfg=cfg)
    assert out["system"][0]["patient_count"] == 285

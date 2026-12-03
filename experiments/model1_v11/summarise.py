"""Verify the archived matched inputs and summarise audited daily estimates without replay."""
import argparse
import csv
import json
from collections import defaultdict
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from health_exam_mas.model1_replications import paired_comparison, summarise_replications
from run import DESIGN, E3, E4, SEEDS

COHORT = ("patient_count", "mean_total_wait_min", "p95_total_wait_min", "mean_cycle_min",
          "mean_total_service_min", "mean_total_travel_min")
STATION = ("queue_entries", "utilisation_pct", "mean_queue_length", "max_queue_length",
           "mean_station_wait_min", "p95_station_wait_min")
METRICS = dict(system=COHORT + ("admitted", "completed", "released_visits", "patients_remaining_at_cutoff",
                               "clearance_min", "makespan_min", "after_cutoff_busy_esu_min"),
               packages=COHORT, stations=STATION + ("after_cutoff_busy_esu_min",), hourly_stations=STATION)
STRATA = ("package", "station_id", "period")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def verify_pair(base, alt, factor):
    check(base["seed"] == alt["seed"] and base["arrival_quantiles"] == alt["arrival_quantiles"],
          "Replicate or arrival quantile mismatch")
    for x, y in zip(base["arrivals"], alt["arrivals"], strict=True):
        for field in ("patient_id", "patient_rank", "xr_mark", "us_mark", "sex_mark"):
            check(x[field] == y[field], f"Unmatched {field}")
        pid = x["patient_id"]
        if factor != "profile":
            check(x["at"] == y["at"], "Registration time changed")
        if factor != "us":
            check(x["package_name"] == y["package_name"] and set(x["route"]) == set(y["route"]),
                  "Required exams changed")
        else:
            expected = set(x["route"]) - {"US"}
            if y["us_mark"] < alt["rules"]["us_probability"]:
                expected.add("US")
            check(set(y["route"]) == expected, "Unexpected uptake change")
        if factor != "route" and set(x["route"]) == set(y["route"]):
            check(x["route"] == y["route"], "Unexpected route change")
        if x["route"] == y["route"] and factor != "travel":
            check(base["travel_paths"][pid] == alt["travel_paths"][pid], "Unmatched travel legs")
        for station in set(x["route"]) & set(y["route"]):
            for field in ("service_quantiles", "service_minutes"):
                if field == "service_minutes" and factor == "cv":
                    continue
                check(base[field][pid][station] == alt[field][pid][station], f"Unmatched {field}")


def store_csv(path, rows):
    fields = dict.fromkeys(k for row in rows for k in row)
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_day(archive, seed, scenario, groups, systems):
    raw = archive.read(f"{seed}/inputs.json")
    inputs = json.loads(raw)
    daily = json.loads(archive.read(f"{seed}/daily.json"))
    system, = daily["system"]
    check(system["input_id"] == sha256(raw).hexdigest() and system["audit"] == "passed", "Input or audit mismatch")
    check(inputs["seed"] == seed and inputs["profile"] == scenario.profile and
          inputs["centre"]["demand"] == scenario.demand and inputs["rules"] == dict(
              mode=scenario.route, predecessors=[], xr_probability=.6, us_probability=scenario.us) and
          set(dict(inputs["centre"]["station_cvs"]).values()) == {scenario.cv} and
          dict(inputs["centre"]["capacities"]) == dict(BD=3, IM=1, OPH=1, XR=1, US=4, ECG=scenario.ecg) and
          inputs["travel"]["profile"] == scenario.travel and inputs["centre"]["cutoff"] == 480,
          f"Unexpected configuration for {scenario.name}, seed {seed}")
    systems.append(system)
    for table, rows in daily.items():
        for row in rows:
            check(row["scenario_id"] == scenario.name and row["replicate_key"] == seed and
                  row["input_id"] == system["input_id"] and row["config_id"] == system["config_id"],
                  "Mismatched daily row")
            group = (table, *(row.get(key) for key in STRATA))
            groups[scenario.name][group].append(row)
    return inputs


def summarise(out):
    groups = defaultdict(lambda: defaultdict(list))
    systems, summaries, contrasts, primary_pairs = [], [], [], []
    references = {s.name: f"E3-A0-{s.demand}" for s in E3 if s.profile == "A1"}
    references.update({s.name: "E3-A1-35" for s in E4})
    design = {s.name: asdict(s) for s in DESIGN}
    for scenario in DESIGN:
        name = scenario.name
        ref = references.get(name)
        with ZipFile(out / f"{name}.zip") as archive:
            check(archive.testzip() is None and len(archive.namelist()) == 4 * len(SEEDS), "Damaged archive")
            if ref:
                changed, = (k for k in design[name] if k != "name" and design[name][k] != design[ref][k])
            for seed in SEEDS:
                inputs = read_day(archive, seed, scenario, groups, systems)
                if ref:
                    with ZipFile(out / f"{ref}.zip") as reference:
                        base = json.loads(reference.read(f"{seed}/inputs.json"))
                    verify_pair(base, inputs, changed)
        check(len(groups[name]) == 65, f"Incomplete daily strata in {name}")
        for group, rows in groups[name].items():
            table = group[0]
            check(len(rows) == len(SEEDS), "Incomplete day count")
            for metric in METRICS[table]:
                summaries.append(dict(table=table, **summarise_replications(rows, metric)))
                if ref:
                    pair = paired_comparison(groups[ref][group], rows, metric)
                    contrasts.append(dict(table=table, factor=changed, **pair["summary"]))
                    if table == "system" and metric == "mean_total_wait_min":
                        primary_pairs.extend(pair["differences"])
    store_csv(out / "daily.csv", systems)
    store_csv(out / "summary.csv", summaries)
    store_csv(out / "paired_summary.csv", contrasts)
    store_csv(out / "primary_pairs.csv", primary_pairs)
    store_csv(out / "scenarios.csv", list(design.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    summarise(parser.parse_args().out)

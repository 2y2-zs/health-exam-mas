"""Isolated M/M/c verification on the production coordinated FCFS runner."""
import argparse
import csv
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from itertools import groupby
from math import factorial, sqrt
from pathlib import Path
from random import Random
from statistics import mean, stdev
import sys

from scipy.stats import t

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from health_exam_mas.model0 import PackageConfig
from health_exam_mas.model1_config import default_model1_config
from health_exam_mas.model1_fcfs import run_model1_fcfs
from health_exam_mas.model1_inputs import ArrivalInput, DayInputs, generate_arrival_times
from health_exam_mas.model1_stochastic import service_time

WINDOWS = {"primary": (100., 1600.), "warm": (200., 1700.), "long": (100., 2350.)}
SEEDS = range(51001, 51385)
STATION = "Q"


def targets(servers, lam, mu):
    load = lam / mu
    rho = load / servers
    if not 0 < rho < 1:
        raise ValueError("A stable, positive load is required")
    tail = load**servers / (factorial(servers) * (1-rho))
    delay_prob = tail / (sum(load**i / factorial(i) for i in range(servers)) + tail)
    wait = delay_prob / (servers * mu - lam)
    return dict(wait_min=wait, queue_length=lam*wait, cycle_min=wait+1/mu, utilisation=rho)


def run_queue(servers, seed):
    lam = .5 * servers
    cfg = replace(default_model1_config(arrival_rate_per_hour=60*lam),
                  station_capacities={STATION: servers}, service_means_minutes={(STATION,None):1.},
                  service_cv=1., packages={"single": PackageConfig(frozenset({STATION}), (STATION,), frozenset())},
                  package_probabilities={"single":1.}, admission_horizon_minutes=max(b for a,b in WINDOWS.values()))
    prefix = f"stage5/mm{servers}/{seed}"
    times = generate_arrival_times(cfg, Random(prefix+"/arrival"))
    patients = tuple(ArrivalInput(f"p{i}", at, i, "single", "M") for i,at in enumerate(times, 1))
    rng = Random(prefix+"/service")
    # random() excludes one; exclude zero before applying the Gamma inverse CDF.
    durations = {}
    for p in patients:
        u = rng.random()
        while u == 0:
            u = rng.random()
        durations[p.patient_id, STATION] = service_time(1., 1., u)
    records = run_model1_fcfs(cfg, DayInputs(patients, durations)).records
    return measure(records, servers, WINDOWS)


def measure(records, servers, windows):
    """Clip post-bucket occupation to fixed windows; follow cohorts through drain."""
    area = {name: [0., 0.] for name in windows}
    arrived, entered, started, departed = {}, {}, {}, {}
    q = busy = 0
    previous = 0.
    for at, bucket in groupby(records, key=lambda r: r.sim_time):
        for name, (lo,hi) in windows.items():
            dt = max(0., min(hi, at) - max(lo, previous))
            area[name][0] += q*dt
            area[name][1] += busy*dt
        previous = at
        for e in bucket:
            pid = e.patient_id
            if e.event_type == "ARRIVAL":
                arrived[pid] = at
            elif e.event_type == "QUEUE_ENTRY":
                entered[pid] = at
                q += 1
            elif e.event_type == "SERVICE_START":
                started[pid] = at
                busy += 1
                q -= 1
            elif e.event_type == "RESOURCE_RELEASE":
                busy -= 1
            elif e.event_type == "DEPARTURE":
                departed[pid] = at
        if q < 0 or not 0 <= busy <= servers or (q and busy != servers):
            raise ValueError("Invalid isolated station queue or occupancy")
    if q or busy or not arrived.keys() == entered.keys() == started.keys() == departed.keys():
        raise ValueError("Incomplete isolated queue drain")
    rows = []
    for name, (lo,hi) in windows.items():
        cohort = [p for p,a in arrived.items() if lo <= a < hi]
        if not cohort:
            raise ValueError("Empty benchmark measurement cohort")
        queue_area, busy_area = area[name]
        rows.append(dict(window=name, start_min=lo, end_min=hi, cohort=len(cohort),
                         wait_min=mean(started[p]-entered[p] for p in cohort),
                         queue_length=queue_area/(hi-lo), cycle_min=mean(departed[p]-arrived[p] for p in cohort),
                         utilisation=busy_area/(servers*(hi-lo))))
    return rows


def assessment(low, high, half, target):
    if half > .035*target:
        return "Inconclusive"
    if low >= .95*target and high <= 1.05*target:
        return "Passed"
    if high < .95*target or low > 1.05*target:
        return "Failed"
    return "Inconclusive"


def summary(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r["servers"],r["window"]].append(r)
    for (c,window), sample in groups.items():
        for metric,target in targets(c,.5*c,1.).items():
            values = [r[metric] for r in sample]
            n = len(values)
            m, sd = mean(values), stdev(values)
            half = float(t.ppf(.975,n-1))*sd/sqrt(n)
            yield dict(servers=c, window=window, metric=metric, n=n, target=target, estimate=m,
                       sample_sd=sd, abs_deviation=abs(m-target), relative_deviation=(m-target)/target,
                       ci95_low=m-half, ci95_high=m+half, half_width=half,
                       assessment=assessment(m-half,m+half,half,target))


def write_rows(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def replicate(task):
    c, seed = task
    return [dict(servers=c, seed=seed, **r) for r in run_queue(c,seed)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    tasks = [(c,k) for c in (1,2) for k in SEEDS]
    rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i, batch in enumerate(pool.map(replicate,tasks),1):
            rows.extend(batch)
            if i % 64 == 0:
                print(f"{i}/{len(tasks)} replications", flush=True)
    write_rows(args.out/"replications.csv",rows)
    write_rows(args.out/"summary.csv",list(summary(rows)))


if __name__ == "__main__":
    main()

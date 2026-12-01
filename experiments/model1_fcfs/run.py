"""From the repository root: python experiments/model1_fcfs/run.py"""
import csv
from pathlib import Path
import sys
from statistics import mean, stdev
from math import sqrt

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "src"))
from health_exam_mas.model1_config import default_model1_config
from health_exam_mas.model1_inputs import generate_day_inputs
from health_exam_mas.model1_fcfs import run_model1_fcfs
from health_exam_mas.model1_analysis import analyse_day


def write_csv(name, rows):
    with (OUT/name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    days, cohort, summary = [], [], []
    for rate in (20, 35, 45):
        cfg = default_model1_config(arrival_rate_per_hour=rate)
        samples = []
        for seed in range(1, 31):
            inputs = generate_day_inputs(cfg, seed=seed)
            trace = run_model1_fcfs(cfg, inputs, run_id=f"FCFS-{rate}-{seed}").records
            daily, patients = analyse_day(trace, cfg, inputs)
            key = dict(rate_per_hour=rate, seed=seed)
            days.append({**key, **daily})
            cohort.extend({**key, **p} for p in patients)
            samples.append(daily)
        for metric in samples[0]:
            values = [d[metric] for d in samples]
            n = len(values)
            m, sd = mean(values), stdev(values)
            # Two-sided Student t critical value, 29 df for the specified 30 days.
            half = 2.045229642132703 * sd / sqrt(n)
            summary.append(dict(rate_per_hour=rate, metric=metric, n_days=n, mean=m,
                                sample_sd=sd, ci95_low=m-half, ci95_high=m+half))
        print(f"{rate}/hour: {len(samples)} days passed", flush=True)
    write_csv("daily.csv", days)
    write_csv("patients.csv", cohort)
    write_csv("summary.csv", summary)


if __name__ == "__main__":
    main()

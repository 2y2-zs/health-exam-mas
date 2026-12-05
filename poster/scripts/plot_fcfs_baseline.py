"""Plot Model 1 V1.1 E3 A1 outcomes from the archived daily summaries."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from generate_figures import GRID, INK, OCHRE, ROOT, TEAL, heading, plt, save, typography

RATES = [20, 35, 45]
COLOURS = [TEAL, OCHRE, INK]
MARKERS = ["o", "s", "^"]


def load_summaries():
    rates = {f"E3-A1-{rate}": rate for rate in RATES}
    archive = pd.read_csv(ROOT / "experiments/model1_v11/results/summary.csv")
    selected = archive.loc[archive["scenario_id"].isin(rates)].copy()
    selected["rate_per_hour"] = selected["scenario_id"].map(rates)
    system = selected.loc[selected["table"] == "system"].set_index(["rate_per_hour", "metric"])
    stations = selected.loc[
        (selected["table"] == "stations") & (selected["metric"] == "utilisation_pct")
    ].set_index(["rate_per_hour", "station_id"])
    if not system.index.is_unique or not stations.index.is_unique:
        raise ValueError("Expected one archived summary row for each scenario and measure")
    return system, stations


def estimates(frame):
    if not frame[["n_days", "n_contributing"]].eq(30).all().all():
        raise ValueError("Expected 30 contributing days for each plotted estimate")
    mean = frame["mean"]
    return mean, np.vstack((mean - frame["ci95_low"], frame["ci95_high"] - mean))


def congestion(summary, *, png=False):
    fig, axes = plt.subplots(1, 3, figsize=(19.5, 8.4))
    fig.subplots_adjust(left=.066, right=.975, bottom=.20, top=.67, wspace=.40)
    heading(fig, "Waiting and unfinished work rise with demand",
            "E3 A1 (R1/T1)  ·  30 days per demand level  ·  Whiskers show pointwise 95% confidence intervals")
    panels = [
        ("Total waiting time", "Minutes", [("mean_total_wait_min", "Mean"), ("p95_total_wait_min", "Mean daily P95")]),
        ("Patients at cutoff", "Patients", [("patients_remaining_at_cutoff", "")]),
        ("Clearance after cutoff", "Minutes", [("clearance_min", "")])]
    for ax, (title, unit, metrics) in zip(axes, panels, strict=True):
        for i, (metric, label) in enumerate(metrics):
            values, errors = estimates(summary.xs(metric, level="metric").loc[RATES])
            x = np.arange(3) + (i-.5)*.16 if len(metrics) == 2 else np.arange(3)
            ax.errorbar(x, values, yerr=errors, fmt=MARKERS[i], color=COLOURS[i],
                        markersize=10, capsize=6, lw=2.2, label=label, zorder=3)
        ax.set_xticks(range(3), RATES)
        ax.set(xlim=(-.4, 2.4), ylim=(0, None), xlabel="Average patients/hour", ylabel=unit)
        ax.set_title(title, fontsize=27, weight="bold", pad=13)
        ax.grid(axis="y", color=GRID)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].legend(loc="upper left", frameon=False, handlelength=1, fontsize=24)
    save(fig, "fcfs_congestion", png=png)


def utilisation(summary, *, png=False):
    fig = plt.figure(figsize=(16.5, 8.6))
    heading(fig, "ECG has the highest mean utilisation at all three demand levels",
            "E3 A1 (R1/T1)  ·  Minutes 0–480  ·  30 days per daily average rate  ·  Pointwise 95% CIs")
    ax = fig.add_axes([.215, .18, .74, .51])
    stations = ["BD", "ECG", "IM", "OPH", "XR", "US"]
    labels = ["Blood draw", "ECG", "Internal medicine", "Ophthalmology", "X-ray", "Ultrasound"]
    for i, rate in enumerate(RATES):
        rows = summary.loc[rate].loc[stations]
        values, errors = estimates(rows)
        ax.errorbar(values, np.arange(6)+(i-1)*.20, xerr=errors, fmt=MARKERS[i],
                    color=COLOURS[i], capsize=5, lw=2.2, markersize=7, label=f"{rate} patients/hour")
    ax.set_yticks(range(6), labels)
    ax.set(ylim=(5.6, -.6), xlim=(0, 101), xlabel="Station utilisation (%)")
    ax.grid(axis="x", color=GRID)
    ax.tick_params(axis="y", length=0, pad=10)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.legend(loc="lower center", bbox_to_anchor=(.46, 1.01), ncol=3,
              frameon=False, handlelength=1.2, columnspacing=1.4)
    save(fig, "fcfs_station_utilisation", png=png)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font-dir", type=Path)
    parser.add_argument("--png", action="store_true", help="Also export 600 DPI PNGs")
    args = parser.parse_args()
    typography(args.font_dir)
    system, stations = load_summaries()
    congestion(system, png=args.png)
    utilisation(stations, png=args.png)

"""Plot the FCFS daily summaries after running experiments/model1_fcfs/run.py."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from generate_figures import GRID, INK, MUTED, OCHRE, ROOT, TEAL, heading, plt, save, typography

RATES = [20, 35, 45]
COLOURS = [TEAL, OCHRE, INK]
MARKERS = ["o", "s", "^"]


def estimates(frame):
    return frame["mean"], np.vstack((frame["mean"] - frame.ci95_low, frame.ci95_high - frame["mean"]))


def congestion(summary, *, png=False):
    fig, axes = plt.subplots(1, 3, figsize=(19.5, 8.4))
    fig.subplots_adjust(left=.066, right=.975, bottom=.20, top=.67, wspace=.40)
    heading(fig, "Waiting and unfinished work rise with demand",
            "FCFS scenario  ·  30 simulated days per demand level  ·  Whiskers show 95% confidence intervals for daily means")
    panels = [
        ("Total waiting time", "Minutes", [("mean_total_wait_min", "Mean"), ("p95_total_wait_min", "Daily P95")]),
        ("Patients at cutoff", "Patients", [("patients_remaining_at_cutoff", "")]),
        ("Clearance after cutoff", "Minutes", [("clearance_min", "")])]
    for ax, (title, unit, metrics) in zip(axes, panels, strict=True):
        for i, (metric, label) in enumerate(metrics):
            values, errors = estimates(summary.xs(metric, level="metric").loc[RATES])
            x = np.arange(3) + (i-.5)*.16 if len(metrics) == 2 else np.arange(3)
            ax.errorbar(x, values, yerr=errors, fmt=MARKERS[i], color=COLOURS[i],
                        markersize=10, capsize=6, lw=2.2, label=label, zorder=3)
        ax.set_xticks(range(3), RATES)
        ax.set(xlim=(-.4, 2.4), ylim=(0, None), xlabel="Patients/hour", ylabel=unit)
        ax.set_title(title, fontsize=27, weight="bold", pad=13)
        ax.grid(axis="y", color=GRID)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].legend(loc="upper left", frameon=False, handlelength=1, fontsize=24)
    save(fig, "fcfs_congestion", png=png)


def utilisation(summary, *, png=False):
    fig = plt.figure(figsize=(16.5, 8.6))
    heading(fig, "ECG has the highest utilisation at all three demand levels",
            "FCFS scenario  ·  Occupied server-minutes during minutes 0–480  ·  95% confidence intervals")
    ax = fig.add_axes([.215, .18, .74, .51])
    stations = ["BD", "ECG", "IM", "OPH", "XR", "US"]
    labels = ["Blood draw", "ECG", "Internal medicine", "Ophthalmology", "X-ray", "Ultrasound"]
    for i, rate in enumerate(RATES):
        rows = summary.loc[rate].loc[[f"util_{s}_pct" for s in stations]]
        values, errors = estimates(rows)
        ax.errorbar(values, np.arange(6)+(i-1)*.20, xerr=errors, fmt=MARKERS[i],
                    color=COLOURS[i], capsize=4, lw=2.2, markersize=9, label=f"{rate} patients/hour")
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
    data = pd.read_csv(ROOT/"experiments/model1_fcfs/summary.csv").set_index(["rate_per_hour", "metric"])
    congestion(data, png=args.png)
    utilisation(data, png=args.png)

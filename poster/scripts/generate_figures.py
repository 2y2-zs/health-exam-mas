"""Draw the V1.1 patient flow, archived example day and poster schedule."""

import argparse
from bisect import bisect_right
import csv
from datetime import date, timedelta
from io import TextIOWrapper
import json
from math import isclose
from pathlib import Path
import re
from zipfile import ZipFile

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
from matplotlib import font_manager, pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

POSTER = Path(__file__).resolve().parents[1]
ROOT = POSTER.parent
OUT = POSTER / "figures"
RESULTS = ROOT / "experiments/model1_v11/results"
EXAMPLE_SCENARIO = "E3-A1-35"
EXAMPLE_SEED = "61000"

INK = "#182F3A"
TEAL = "#006C70"
OCHRE = "#A14D1D"
GRID = "#D1DCDB"
MUTED = "#415861"
PALE = "#EDF4F2"
FONT = "Times New Roman"
NAMES = {"BD": "Blood\ndraw", "ECG": "ECG", "IM": "Internal\nmedicine",
         "OPH": "Ophthalmology", "XR": "X-ray", "US": "Ultrasound"}


def typography(directory):
    if directory:
        for file in sorted(directory.glob("*.ttf")):
            font_manager.fontManager.addfont(str(file))
    for weight in ("normal", "bold"):
        prop = font_manager.FontProperties(family=FONT, weight=weight)
        file = font_manager.findfont(prop, fallback_to_default=False)
        if font_manager.get_font(file).family_name != FONT:
            raise ValueError(f"Install {FONT} or supply the TTF directory with --font-dir")
    plt.rcParams.update({"font.family": FONT, "font.size": 24, "text.color": INK,
                         "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
                         "axes.edgecolor": MUTED, "figure.facecolor": "white",
                         "svg.fonttype": "path", "svg.hashsalt": "psp305-poster"})


def save(fig, name, *, png=False):
    svg = OUT / f"{name}.svg"
    fig.savefig(svg, metadata={"Date": None})
    svg.write_text(re.sub(r"[ \t]+\n", "\n", svg.read_text(encoding="utf-8")), encoding="utf-8")
    if png:
        fig.savefig(OUT / f"{name}.png", dpi=600)
    plt.close(fig)


def heading(fig, title, subtitle):
    fig.text(.045, .965, title, va="top", fontsize=35, weight="bold")
    fig.text(.045, .875, subtitle, va="top", fontsize=24, color=MUTED)


def example_day():
    with ZipFile(RESULTS / f"{EXAMPLE_SCENARIO}.zip") as archive:
        inputs = json.loads(archive.read(f"{EXAMPLE_SEED}/inputs.json"))
        with archive.open(f"{EXAMPLE_SEED}/patients.csv") as raw:
            with TextIOWrapper(raw, encoding="utf-8", newline="") as patients:
                rows = list(csv.DictReader(patients))
    with (RESULTS / "daily.csv").open(encoding="utf-8", newline="") as daily:
        totals = next(
            row for row in csv.DictReader(daily)
            if row["scenario_id"] == EXAMPLE_SCENARIO and row["replicate_key"] == EXAMPLE_SEED
        )
    return inputs, rows, totals


def patient_flow(inputs, *, png=False):
    rules = inputs["rules"]
    capacities = dict(inputs["centre"]["capacities"])
    xr, us = rules["xr_probability"], rules["us_probability"]
    core = ("BD", "ECG", "IM", "OPH")
    packages = [
        ("Core", (1 - xr) * (1 - us), core),
        ("Core + XR", xr * (1 - us), (*core, "XR")),
        ("Core + US", (1 - xr) * us, (*core, "US")),
        ("Core + XR + US", xr * us, (*core, "XR", "US")),
    ]

    fig = plt.figure(figsize=(18, 7.6))
    heading(fig, "Four examination packages share six stations",
            "Model 1 V1.1. Filled circles mark required examinations.")
    ax = fig.add_axes([.045, .09, .91, .67], xlim=(0, 11), ylim=(-.35, 4.65))
    ax.axis("off")
    ax.text(0, 3.85, "Package", va="center", weight="bold")
    ax.text(2.43, 3.85, "Share", va="center", ha="center", weight="bold")
    x = {station: 3.45 + 1.40 * i for i, station in enumerate(NAMES)}
    for station, pos in x.items():
        ax.text(pos, 3.95, NAMES[station], ha="center", va="center", linespacing=.95)
        capacity = capacities[station]
        ax.text(pos, 3.30, f"{capacity} server" + ("s" if capacity != 1 else ""),
                color=MUTED, ha="center", va="center")
    ax.plot([0, 11], [2.95, 2.95], lw=1.4, color=GRID)
    for i, (package, share, exams) in enumerate(packages):
        y = 2.52 - .72 * i
        ax.text(0, y, package, va="center", weight="bold")
        ax.text(2.43, y, f"{share:.0%}", va="center", ha="center")
        ax.scatter([x[station] for station in exams], [y] * len(exams), s=160, color=TEAL)
    fig.text(.045, .04, "R1 starts with blood draw and then follows a patient-specific eligible order.",
             fontsize=24, color=MUTED)
    save(fig, "patient_flow", png=png)


def cutoff_and_drain(inputs, patients, daily, *, png=False):
    arrivals = sorted(float(patient["arrival_min"]) for patient in patients)
    departures = sorted(float(patient["departure_min"]) for patient in patients)
    planned = {patient["patient_id"]: patient["at"] for patient in inputs["arrivals"]}
    observed = {patient["patient_id"]: float(patient["arrival_min"]) for patient in patients}
    cutoff = inputs["centre"]["cutoff"]
    final = departures[-1]
    remaining = bisect_right(arrivals, cutoff) - bisect_right(departures, cutoff)
    clearance = final - cutoff
    if (
        daily["audit"] != "passed"
        or planned != observed
        or len(observed) != len(arrivals)
        or len(arrivals) != int(daily["admitted"])
        or len(departures) != int(daily["completed"])
        or arrivals[-1] > cutoff
        or remaining != int(daily["patients_remaining_at_cutoff"])
        or not isclose(final, float(daily["last_departure_min"]))
        or not isclose(clearance, float(daily["clearance_min"]))
    ):
        raise ValueError("Example patients do not reconcile with the archived inputs and daily audit")
    print(f"{EXAMPLE_SCENARIO} seed {EXAMPLE_SEED}: {len(arrivals)} admitted, "
          f"{len(departures)} completed, {remaining} remaining at {cutoff:g}, "
          f"final departure {final:.9f}, clearance {clearance:.9f} min")

    fig = plt.figure(figsize=(16.8, 9.0))
    heading(fig, "Admissions stop while examinations continue",
            f"V1.1 FCFS. E3 A1 (R1/T1), average {inputs['centre']['demand']:g} patients/hour, seed {EXAMPLE_SEED}.")
    ax = fig.add_axes([.092, .16, .60, .59])
    ax.step([0, *arrivals, final], [0, *range(1, len(arrivals) + 1), len(arrivals)], where="post",
            color=TEAL, lw=2.2, label="Admitted", zorder=3)
    ax.step([0, *departures], range(len(departures) + 1), where="post",
            color=OCHRE, lw=2, ls=(0, (5, 1.8)), label="Completed", zorder=4)
    ax.axvspan(cutoff, final, color=PALE, zorder=0)
    ax.axvline(cutoff, ls=":", lw=2.0, color=INK)
    ax.scatter([final], [len(departures)], color=OCHRE, s=60, zorder=5)
    ax.set(xlim=(0, final * 1.06), ylim=(0, len(arrivals) * 1.10),
           xlabel="Simulation time (min)", ylabel="Cumulative patients")
    ax.set_xticks(range(0, int(final * 1.06) + 1, 100))
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", lw=.8, color=GRID)
    ax.legend(loc="upper left", frameon=False, handlelength=1.7)
    for i, (label, value) in enumerate([
        ("Admission cutoff", f"{cutoff:g} min"), ("Patients remaining at cutoff", str(remaining)),
        ("Final departure time", f"{final:.2f} min"), ("Clearance time", f"{clearance:.2f} min"),
        ("Total admitted / completed", f"{len(arrivals)} / {len(departures)}")]):
        y = .756 - i*.135
        fig.text(.722, y, label, va="top", fontsize=24, color=MUTED)
        fig.text(.722, y-.047, value, va="top", fontsize=29, weight="bold", color=TEAL)
    save(fig, "cutoff_and_drain", png=png)


def gantt_chart(*, png=False):
    source = (POSTER / "gantt.md").read_text(encoding="utf-8")
    as_of = date.fromisoformat(re.search(r"Status as of (\d{4}-\d{2}-\d{2})", source)[1])
    block = source.split("```mermaid\n", 1)[1].split("```", 1)[0]
    rows, ends = [], {}
    for line in map(str.strip, block.splitlines()):
        if line.startswith("section "):
            rows.append((line.removeprefix("section "), None))
        elif ":" in line:
            label, spec = line.split(":", 1)
            *flags, key, start, end = [item.strip() for item in spec.split(",")]
            start = ends[start[6:]] if start.startswith("after ") else date.fromisoformat(start)
            end = start + timedelta(days=int(end[:-1])) if end.endswith("d") else date.fromisoformat(end)
            ends[key] = end
            rows.append((label.strip(), (start, end, flags)))

    fig = plt.figure(figsize=(21.5, 13.2))
    fig.text(.037, .973, "Project schedule and submission milestones", va="top", fontsize=35, weight="bold")
    fig.text(.039, .922, f"Status on {as_of:%d %B %Y}  ·  Future work windows are planning targets",
             color=MUTED, va="top")
    ax = fig.add_axes([.405, .075, .556, .749])
    ax.set_ylim(len(rows)-.4, -.7)
    ax.set_xlim(date(2026,11,1), max(ends.values())+timedelta(days=6))
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.tick_params(axis="x", length=0, pad=8)
    ax.spines[:].set_visible(False)
    ax.set_yticks([])
    ax.grid(axis="x", color=GRID, lw=1)
    ax.set_axisbelow(True)
    fig.legend(handles=[
        Patch(facecolor=TEAL, label="Completed"), Patch(facecolor=OCHRE, label="In progress"),
        Patch(facecolor="white", edgecolor=MUTED, hatch="//", label="Planned"),
        Line2D([], [], ls="", marker="D", ms=11, color=INK, label="Milestone")],
        loc="upper left", bbox_to_anchor=(.026, .894), frameon=False, ncol=4,
        borderaxespad=0, handlelength=1.15, columnspacing=1.25)
    for y, (label, task) in enumerate(rows):
        if task is None:
            ax.axhspan(y-.48, y+.46, color=PALE, zorder=0)
            ax.text(-.66, y, label, transform=ax.get_yaxis_transform(), va="center",
                    weight="bold", color=TEAL, clip_on=False)
            continue
        start, end, flags = task
        done = "done" in flags
        active = start <= as_of < end and not done
        color = TEAL if done else OCHRE if active else MUTED
        name = label
        if "milestone" in flags:
            ax.plot(start, y, marker="D", ms=12, mfc=color if done else "white",
                    mec=color, mew=2.4)
            name += f"  ·  {start:%d %b}"
        else:
            ax.barh(y, (end-start).days, left=mdates.date2num(start), height=.5,
                    color=color if done or active else "white", edgecolor=color,
                    linewidth=1.4, hatch=None if done or active else "//")
        ax.text(-.66, y, name, transform=ax.get_yaxis_transform(), va="center", clip_on=False)
    ax.set_xlabel("November 2026 – May 2027", labelpad=9)
    save(fig, "gantt_chart", png=png)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font-dir", type=Path, help="Directory of Times New Roman TTFs if not installed")
    parser.add_argument("--png", action="store_true", help="Also export 600 DPI PNGs")
    args = parser.parse_args()
    typography(args.font_dir)
    inputs, patients, daily = example_day()
    patient_flow(inputs, png=args.png)
    cutoff_and_drain(inputs, patients, daily, png=args.png)
    gantt_chart(png=args.png)

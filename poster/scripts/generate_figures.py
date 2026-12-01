"""Generate the three interim poster figures. See poster/README.md for usage."""

import argparse
from bisect import bisect_right
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
from matplotlib import font_manager, pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

POSTER = Path(__file__).resolve().parents[1]
ROOT = POSTER.parent
OUT = POSTER / "figures"
sys.path.insert(0, str(ROOT / "src"))
from health_exam_mas.model1_config import default_model1_config
from health_exam_mas.model1_fcfs import run_model1_fcfs
from health_exam_mas.model1_inputs import generate_day_inputs

INK = "#182F3A"
TEAL = "#006C70"
OCHRE = "#A14D1D"
GRID = "#D1DCDB"
MUTED = "#415861"
PALE = "#EDF4F2"
FONT = "Times New Roman"
SEED = 7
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


def arrow(ax, start, end, color=TEAL):
    ax.annotate("", xy=end, xytext=start, arrowprops={
        "arrowstyle": "-|>", "mutation_scale": 19, "lw": 2, "color": color,
        "shrinkA": 0, "shrinkB": 0})


def patient_flow(cfg, *, png=False):
    fig = plt.figure(figsize=(18, 7.6))
    heading(fig, "Patient flow through the examination centre",
            "Each row traces one package. Filled circles mark required examinations in visit order.")
    ax = fig.add_axes([.035, .04, .935, .72], xlim=(0, 11), ylim=(0, 5.1))
    ax.axis("off")
    ax.text(.12, 4.62, "Poisson arrival", va="center", weight="bold")
    arrow(ax, (1.64, 4.62), (2.17, 4.62))
    ax.text(2.32, 4.62, "Package assignment", va="center", weight="bold")
    arrow(ax, (4.36, 4.62), (4.9, 4.62))
    ax.text(5.05, 4.62, "Fixed examination route", va="center", weight="bold")
    ax.plot([.1, 10.95], [4.06, 4.06], lw=1.4, color=GRID)
    order = max((p.fixed_route for p in cfg.packages.values()), key=len)
    x = {station: 1.99 + 1.34*i for i, station in enumerate(order)}
    ax.text(.1, 3.12, "Package\nshare", va="center", weight="bold")
    for station, pos in x.items():
        ax.text(pos, 3.43, NAMES[station], ha="center", va="center", linespacing=.95)
        n = cfg.station_capacities[station]
        ax.text(pos, 2.65, f"{n} server" + ("s" if n != 1 else ""), color=MUTED, ha="center", va="center")
    ax.text(10.25, 3.39, "Patient\ndeparture", ha="center", va="center", linespacing=.95)
    for i, (package, spec) in enumerate(cfg.packages.items()):
        y = 2.03 - .80*i
        if tuple(sorted(spec.fixed_route, key=x.get)) != spec.fixed_route:
            raise ValueError("Package order is incompatible with a common route diagram")
        ax.text(.10, y, f"{package}  {cfg.package_probabilities[package]:.0%}", va="center", weight="bold")
        arrow(ax, (1.30, y), (10.36, y))
        ax.scatter([x[s] for s in spec.fixed_route], [y]*len(spec.fixed_route),
                   s=195, c=TEAL, edgecolors="white", linewidths=1.4, zorder=4)
    save(fig, "patient_flow", png=png)


def cutoff_and_drain(cfg, *, png=False):
    inputs = generate_day_inputs(cfg, seed=SEED)
    records = run_model1_fcfs(cfg, inputs).records
    arrivals = [e for e in records if e.event_type == "ARRIVAL"]
    departures = [e for e in records if e.event_type == "DEPARTURE"]
    planned = Counter(a.patient_id for a in inputs.arrivals)
    if planned != Counter(e.patient_id for e in arrivals) or planned != Counter(e.patient_id for e in departures):
        raise ValueError("Admission or departure accounting differs from the input day")
    a = [e.sim_time for e in arrivals]
    d = [e.sim_time for e in departures]
    cutoff = cfg.admission_horizon_minutes
    final = d[-1]
    remaining = bisect_right(a, cutoff) - bisect_right(d, cutoff)
    clearance = final - cutoff
    visits = sum(e.event_type == "RESOURCE_RELEASE" for e in records)
    # Compare the trace with the recorded scenario at the table's published precision.
    rate = cfg.arrival_rate_per_hour
    table = (ROOT / "docs/VERIFICATION.md").read_text(encoding="utf-8")
    row = re.search(rf"^\| {rate:g} \| {SEED} \| ([^\n]+?) \|$", table, re.M)
    measured = (len(d), visits, remaining, f"{clearance:.2f}")
    if not row:
        raise ValueError("Verification row missing for the requested rate and seed")
    counts = row[1].replace(",", "").split(" | ")
    expected = (*map(int, counts[:3]), counts[3])
    if measured != expected:
        raise ValueError(f"Verification mismatch: trace {measured}, record {expected}")
    print(f"{len(a)} admitted, {len(d)} completed, {visits} visits released, "
          f"{remaining} remaining at {cutoff:g}, final departure {final:.9f}, clearance {clearance:.9f} min")

    fig = plt.figure(figsize=(16.8, 9.0))
    heading(fig, "Admissions stop while examinations continue",
            f"Six-station FCFS simulation  ·  {rate:g} patients/hour  ·  Seed {SEED}")
    ax = fig.add_axes([.092, .16, .60, .59])
    ax.step([0, *a, final], [0, *range(1, len(a)+1), len(a)], where="post",
            color=TEAL, lw=2.2, label="Admitted", zorder=3)
    ax.step([0, *d], range(len(d)+1), where="post",
            color=OCHRE, lw=2, ls=(0, (5, 1.8)), label="Completed", zorder=4)
    ax.axvspan(cutoff, final, color=PALE, zorder=0)
    ax.axvline(cutoff, ls=":", lw=2.0, color=INK)
    ax.scatter([final], [len(d)], color=OCHRE, s=60, zorder=5)
    ax.set(xlim=(0, final*1.03), ylim=(0, len(a)*1.10),
           xlabel="Simulation time (min)", ylabel="Cumulative patients")
    ax.set_xticks(range(0, int(final*1.03) + 1, 100))
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", lw=.8, color=GRID)
    ax.legend(loc="upper left", frameon=False, handlelength=1.7)
    for i,(label, value) in enumerate([
        ("Admission cutoff", f"{cutoff:g} min"), ("Patients remaining at cutoff", str(remaining)),
        ("Final departure time", f"{final:.2f} min"), ("Clearance time", f"{clearance:.2f} min"),
        ("Total admitted / completed", f"{len(a)} / {len(d)}")]):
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
            rows.append((label.strip(), (key, start, end, flags)))

    # Short labels keep the poster legible. Dates and dependencies come from the Mermaid source.
    short = {"design": "Model 0 design and research scope", "checkpoint": "Model 0 prototype committed",
             "m0_gate": "Model 0 independent acceptance", "m1_runner": "Model 1 six-station FCFS runner",
             "m1_checks": "Integration checks and six runs", "poster": "Poster and presentation video",
             "interim": "Interim Poster due", "invariants": "Model 1 invariant checks",
             "baseline": "FCFS baseline analysis", "methods": "Introduction, literature and methods",
             "rq2": "Matched-day RQ2 comparisons", "assemble": "Assemble Dissertation draft",
             "review": "Review draft and citations", "draft": "Draft to supervisor (internal)",
             "followup": "Supervisor feedback and follow-up", "sensitivity": "Sensitivity analysis",
             "demo_prep": "Prepare oral demonstration", "demo": "Oral demonstration due",
             "revision": "Revise Dissertation", "final_due": "Dissertation due"}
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
        key, start, end, flags = task
        done = "done" in flags
        active = start <= as_of < end and not done
        color = TEAL if done else OCHRE if active else MUTED
        name = short.get(key, label)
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
    config = default_model1_config(arrival_rate_per_hour=35)
    patient_flow(config, png=args.png)
    cutoff_and_drain(config, png=args.png)
    gantt_chart(png=args.png)

# Interim poster figures

## Model 1 figures and captions

**Figure 1.** Patients follow the fixed examination route for their assigned package. A filled circle marks a required examination. Server counts indicate parallel capacity at each station. [SVG](patient_flow.svg) · [PNG](patient_flow.png)

**Figure 2.** Cumulative admissions and departures in a single FCFS run at 35 patients/hour (seed 7). The shaded interval extends from the admission cutoff to the final departure. The gap between the curves at cutoff counts patients still in the centre. [SVG](cutoff_and_drain.svg) · [PNG](cutoff_and_drain.png)

**Figure 3.** Project schedule as of 2 December 2026. The Model 1 invariant checks and 90-day FCFS baseline were completed on 1 December. Bars show work windows and diamonds mark milestones. Filled diamonds identify completed milestones and open diamonds identify upcoming ones. [SVG](gantt_chart.svg) · [PNG](gantt_chart.png)

Run `python poster/figures/generate_figures.py` from the repository root with the project dependencies and Times New Roman installed. Alternatively, pass `--font-dir PATH` pointing to the regular and bold Times New Roman TTFs. The script reads the package routes and capacities from the Model 1 configuration, replays the FCFS day, checks the published row in [VERIFICATION.md](../../docs/VERIFICATION.md), and reads task dates and dependencies from [gantt.md](../gantt.md).

For a 36 × 48 in poster, place the three figures at widths of at least 18, 16.8 and 21.5 in, respectively, to retain the 24 pt minimum label size. Use a spanning panel for the Gantt chart. The SVGs preserve font outlines. The PNGs are exported at 600 DPI at those native widths.

## FCFS baseline experiment

**Figure 4.** Total waiting time, patients still in the centre at minute 480, and clearance time under three arrival rates. Symbols show means over 30 simulated days. Daily P95 is computed within each day before averaging. Whiskers are two-sided 95% confidence intervals for the corresponding day-level mean. [SVG](fcfs_congestion.svg) · [PNG](fcfs_congestion.png)

**Figure 5.** Mean station utilisation over minutes 0–480 with 95% confidence intervals across 30 days at each arrival rate. Busy time after cutoff is excluded from both the numerator and the observation window. [SVG](fcfs_station_utilisation.svg) · [PNG](fcfs_station_utilisation.png)

Regenerate the baseline CSVs with `python experiments/model1_fcfs/run.py`, then run `python poster/figures/plot_fcfs_baseline.py` (same optional `--font-dir PATH`). Native widths are 19.5 and 16.5 inches, respectively. Both figures describe an uncalibrated simulation scenario.

## Earlier Model 0 draft images

AI-assisted visual drafts created 2026-11-24, based on Model 0 specification and verification plan at development revision `1d51704`. Student review required before assessment use; record AI assistance in Appendix B.

- `01_mas_architecture.png`: conceptual architecture. Correction needed: coordinator and travel handling already exist in Model 0; the dashed legend must not imply they are deferred. Policy experiments are planned, not completed. Routing does not directly assign a resource: travel precedes station queue entry.
- `02_agent_interaction.png`: conceptual interaction sequence, not actual method calls or trace. Coordinator orders domain phases; Station owns selection, completion and release. Model 0 patients follow B0.
- `03_patient_lifecycle.png`: conceptual successful patient lifecycle; transitions after service require resource release and committed state.
- `04_centre_layout.png`: synthetic illustrative spatial layout, not a measured floor plan or calibrated travel network. Model 0 travel times are A–B 1, B–C 1, A–C 2 minutes; entrance to first station 0.
- `05_queue_policy_comparison.png`: illustrative service orders for four waiting patients, expected service durations 5, 2, 8, 3 min. Read displayed service order left to right, regardless of server icon placement. SPT is a candidate, not selected or evaluated. Patient labels are illustrative, not package identifiers.
- `06_verification_timeline.png`: T01 theoretical expectation (A 0–4, travel 4–5, B 5–8; wait 0), not a new execution result.
- `01_mas_architecture_earlier_draft.png`: earlier conceptual draft, not preferred for final poster.

References: `../../docs/MODEL_SPEC.md`, `../../docs/VERIFICATION.md`, `../../docs/RESEARCH.md`, `../../PROJECT_PROGRESS.md`.

These raster drafts are not editable SVGs. No Gate 1 completion, new research results, or real hospital layout is claimed.

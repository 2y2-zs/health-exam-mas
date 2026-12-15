# Interim Poster

The [English poster](interim_poster.md) presents **Model 1 V1.1** in the eight official template sections. The poster and video are due **16 December 2026 at 12:00** and count for **20% of the module mark**. The [Gantt plan](gantt.md) supplies task dates and milestones for Figure 3.

## Submission

- Use the official Interim Poster Template and retain its headings in order: Abstract, Introduction, Motivation & Research Questions, Research Methodology, Performance Verification, Comparison & Evaluation, Conclusion & Plan for S2, and References.
- Use Times New Roman, at least 24 pt (28 pt recommended), and IEEE references. At final size, supply colour and greyscale images at 300 DPI and line art and tables at 600 DPI.
- Explain the research questions, method, verified progress, limitations, risks and next steps. Include the winter holiday and Semester 2 Gantt chart. Methodology, planning and progress together account for 40% of the poster rubric. Use evidence you have reviewed and can explain.
- Record the five-minute presentation in your own voice, with yourself visible throughout. Submit the MP4 (H.264 video and AAC audio) via the LMO MAM link and verify playback. Name submitted files `Student Name-ID Number`.
- Consult the 2026/27 Module Handbook (PDF pp. 4–5), Week 9 S1 Assessment Introduction (pp. 3–12, 16), template and Appendix A on LMO. Download Appendix B there. Complete Student Information and Parts A and C, and Part B for each AI tool and distinct use (version, date, purpose, contribution and student review). Keep course originals, disclosures, identifiers and the video in the local course folder.

## Figures

Use the SVGs in PowerPoint. On a 36 × 48 in poster, the widths below retain labels of at least 24 pt. Use a spanning panel for the Gantt chart.

| Figure | Minimum width | Caption |
| --- | ---: | --- |
| [1. Exam packages and station capacities](figures/patient_flow.svg) | 18 in | Filled circles show the required exams for each V1.1 package. In the main R1 scenarios, blood draw is first and each patient follows an eligible ordering of the remaining exams. Server counts show each station's parallel capacity. |
| [2. Cutoff and drain](figures/cutoff_and_drain.svg) | 16.8 in | Cumulative admissions and departures for the archived E3-A1-35 day at 35 patients/hour (seed 61000). At minute 480 three of 293 patients remained. The last departure was at minute 483.62. |
| [3. Project schedule](figures/gantt_chart.svg) | 21.5 in | Filled diamonds mark completed milestones and open diamonds mark planned ones. Dynamic multi-agent simulation and Intelligent Scheduling run as parallel S2 research tracks with shared evaluation. |
| [4. Waiting and congestion](figures/fcfs_congestion.svg) | 19.5 in | Total patient waiting, patients remaining at cutoff and clearance time for the three E3 A1 morning-peak scenarios. Points average 30 days per scenario. P95 is calculated within each day. Whiskers show 95% confidence intervals for the day-level means. |
| [5. Station utilisation](figures/fcfs_station_utilisation.svg) | 16.5 in | Share of available server-minutes occupied during minutes 0–480 at each station. Points and whiskers show means and 95% confidence intervals for 30 days per E3 A1 demand level. |

## Reproduce the figures

From the repository root, with the project dependencies and Times New Roman installed:

```shell
python poster/scripts/generate_figures.py
python poster/scripts/plot_fcfs_baseline.py
```

Both commands write SVGs to `poster/figures/`. Add `--png` to either command to also export local 600 DPI PNGs. Use `--font-dir PATH` for a directory containing the regular and bold Times New Roman TTFs.

The first command uses the [V1.1 model specification](../docs/MODEL_SPEC.md#model-1-v11-accepted-fcfs-baseline), archived [E3-A1-35 scenario data](../experiments/model1_v11/results/E3-A1-35.zip), the [daily audit totals](../experiments/model1_v11/results/daily.csv) and the [Gantt plan](gantt.md). The second reads the saved [V1.1 summary](../experiments/model1_v11/results/summary.csv) for the three A1 scenarios. The English poster also cites paired results from the [Stage 6 paired summary](../experiments/model1_v11/results/paired_summary.csv). These experiment results were archived at `c2a261f` using the Stage 5 model revision `8e8c99f`. See the [Stage 6 verification record](../docs/VERIFICATION.md#stage-6-execution-record) for audit results and the [student-confirmed Stage 7 acceptance](../docs/VERIFICATION.md#stage-7-student-acceptance). The scenarios are synthetic and await external calibration.

## Earlier AI-assisted figures

On 24 November 2026, AI assistance was used to draft Model 0 architecture (two versions), agent interaction, patient lifecycle, a synthetic layout, an illustrative service-order comparison and a theoretical T01 timeline. The source was the Model 0 specification and verification plan at revision `1d51704`. These conceptual drawings require student review and disclosure in Appendix B if used. The images, original source list and figure-specific limitations remain in the [historical figure directory](https://github.com/2y2-zs/health-exam-mas/tree/7e1ad6d827170388cfe68c130521258d2cfbfe58/poster/figures).

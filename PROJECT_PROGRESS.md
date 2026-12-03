# Project progress

Updated 2026-12-03. The active development branch is `model1/v1.1`. [Research scope](docs/RESEARCH.md) · [Verification record](docs/VERIFICATION.md).

## Completed

- Model 0 A/B/C coordinated FCFS implementation, synthetic T01–T10 cases and I1–I9 contract are in the repository. The student reports **independent Gate 1 acceptance on 2026-11-30, with all scenarios passing** in Learning V2. The independent console and raw logs were not committed; this statement is a student report, separate from the archived development checks.
- Assistant-supported Model 0 development checks at `10ac833` recorded 13 selected checks passed and a full suite of 178 passed / 2 historical Native failures. Raw evidence remains under [docs/evidence](docs/evidence); neither Native failure is hidden or called a pass.
- Model 1 V1.0 scenario configuration and reusable, seeded Poisson arrival, package/sex and Gamma service input generation are implemented in [model1_config.py](src/health_exam_mas/model1_config.py) and [model1_inputs.py](src/health_exam_mas/model1_inputs.py). The targeted Model 1 input checks were reported as **33 passed** at code checkpoint `f528f02` during development; this is an input-component check, not a complete Model 1 acceptance or experiment.
- [The Model 1 FCFS runner](src/health_exam_mas/model1_fcfs.py) connects the six stations and a `DayInputs` plan to the coordinated simulation. Development checks cover a deterministic six-station case, replay of one generated day, and cutoff and drain at 20, 35 and 45 arrivals/hour with seeds 7 and 19.

- Model 1 FCFS baseline analysis is complete for the 90 specified stochastic days. Applicable I1–I9 checks passed on all runs. [Daily metrics and summary statistics](experiments/model1_fcfs/) · [Definitions and verification](docs/VERIFICATION.md#model-1-fcfs-baseline-experiment).

- Model 1 V1.1 Stage 1 implements matched patient marks, four packages and patient-specific R0/R1/R2 routes. [Stage 1 verification](docs/VERIFICATION.md#stage-1-development-check-2026-12-02).

- Model 1 V1.1 Stage 2 implements matched A0/A1/A2 arrivals, station-specific Gamma quantiles and versioned replay. [Stage 2 verification](docs/VERIFICATION.md#stage-2-stochastic-input-checks-2026-12-02).

- Model 1 V1.1 Stage 3 integrates directed T1 and uniform T0 travel with the shared Coordinator. The deterministic reference and versioned replay checks passed. [Stage 3 verification](docs/VERIFICATION.md#stage-3-spatial-checks-2026-12-03).

- Model 1 V1.1 Stage 4 implements patient, visit, package, station, hourly and system outcomes, plus daily and paired inference. The deterministic cases passed the full-centre conservation checks. [Stage 4 verification](docs/VERIFICATION.md#stage-4-performance-checks-2026-12-03).

- Model 1 V1.1 Stage 5 completed the E1/E2 gate. The isolated M/M/1 and M/M/2 production-path benchmarks met the fixed equivalence and precision criteria in all three windows. [Gate and reproducibility evidence](docs/VERIFICATION.md#stage-5-verification-gate).

- Model 1 V1.1 Stage 6 completed the 450 planned exploratory E3/E4 scenario-days. [Execution and archived results](docs/VERIFICATION.md#stage-6-execution-record). Stage 7 remains with the student.

## In progress

- Prepare the Interim Poster and explain what is implemented versus planned. The official poster/video deadline is **2026-12-16 12:00** (PSP305 2026/27 Module Handbook, p. 4). [Poster materials](poster/README.md).
- Write the research context, literature review and methods alongside implementation. The internal goal is a complete Dissertation draft for the supervisor by **2027-02-05**; [poster Gantt](poster/gantt.md) is a planning artefact and may lag current development.

## Not yet completed

- Operating-data calibration and external validation.
- Selection and implementation of non-FCFS RQ2 policies, outcome definitions, matched-input comparison experiments and findings. SPT, LST and SERPT are candidates only.
- Optional Model 2 behaviour and RQ3 improvement.

The official Oral Project Demonstration and Dissertation deadlines recorded from the PSP305 2026/27 Module Handbook (p. 6) are **2027-04-05 23:59** and **2027-05-09 23:59**. Future results should name the code revision, environment, input source and actual execution record.

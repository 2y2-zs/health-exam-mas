# Project progress

Updated 2026-12-01. The active development branch is `model1/v1.0`. The last code checkpoint reviewed for this document is `f528f021d2752a6472cd991e96bdef40b4d02517`. [Research scope](docs/RESEARCH.md) · [Verification record](docs/VERIFICATION.md).

## Completed

- Model 0 A/B/C coordinated FCFS implementation, synthetic T01–T10 cases and I1–I9 contract are in the repository. The student reports **independent Gate 1 acceptance on 2026-11-30, with all scenarios passing** in Learning V2. The independent console and raw logs were not committed; this statement is a student report, separate from the archived development checks.
- Assistant-supported Model 0 development checks at `10ac833` recorded 13 selected checks passed and a full suite of 178 passed / 2 historical Native failures. Raw evidence remains under [docs/evidence](docs/evidence); neither Native failure is hidden or called a pass.
- Model 1 V1.0 scenario configuration and reusable, seeded Poisson arrival, package/sex and Gamma service input generation are implemented in [model1_config.py](src/health_exam_mas/model1_config.py) and [model1_inputs.py](src/health_exam_mas/model1_inputs.py). The targeted Model 1 input checks were reported as **33 passed** at code checkpoint `f528f02` during development; this is an input-component check, not a complete Model 1 acceptance or experiment.

## In progress

- Connect six configured stations and their travel map to the coordinated path, then supply each visit's prerecorded service duration. Verify a small deterministic multi-station run before a stochastic day and drain-to-completion check.
- Prepare the Interim Poster and explain what is implemented versus planned. The official poster/video deadline is **2026-12-16 12:00** (PSP305 2026/27 Module Handbook, p. 4). [Poster materials](poster/README.md).
- Write the research context, literature review and methods alongside implementation. The internal goal is a complete Dissertation draft for the supervisor by **2027-02-05**; [poster Gantt](poster/gantt.md) is a planning artefact and may lag current development.

## Not yet completed

- A complete stochastic six-station Model 1 FCFS runner, repeated-run verification, operating-data calibration or external validation.
- Selection and implementation of non-FCFS RQ2 policies, outcome definitions, matched-input comparison experiments and findings. SPT, LST and SERPT are candidates only.
- Optional Model 2 behaviour and RQ3 improvement.

The official Oral Project Demonstration and Dissertation deadlines recorded from the PSP305 2026/27 Module Handbook (p. 6) are **2027-04-05 23:59** and **2027-05-09 23:59**. Future results should name the code revision, environment, input source and actual execution record.

# Verification and recorded results

Verification asks whether the implementation follows [MODEL_SPEC.md](MODEL_SPEC.md). External validation asks whether the model is adequate for a particular health examination centre; the Model 0 synthetic fixture cannot establish that. This file holds the expected contract and the **status of recorded checks**, not a new execution claim.

## Model 0 invariants

Use a fresh empty environment per case unless stated. Model 0 quantities and six-phase event order are defined in [MODEL_SPEC.md](MODEL_SPEC.md). Ranks are stable, with u1 < u2 < u3 < u4 when those patients appear.

| ID | Invariant |
| --- | --- |
| I1 | At every domain boundary, `0 ≤ Busy_j(t) ≤ Capacity_j`. |
| I2 | Each patient has one lifecycle state and at most one active visit/resource assignment. |
| I3 | `CompletedTests ⊆ RequiredTests`; no duplicate service; FINISHED iff all required tests are completed. |
| I4 | Recommendation, queue entry and service start respect hard predecessors. |
| I5 | Travel and service have specified durations; no queue entry before travel completes; waiting is nonnegative. |
| I6 | FCFS uses `(queue_entry_time, patient_rank)`; an idle server does not leave an eligible waiter idle. |
| I7 | `Admitted = Active + Finished`; rejected attempts are separate; a drained run has `Active = 0`. |
| I8 | A successful visit has exactly one queue entry, grant/start, completion and release; no request after FINISHED. |
| I9 | Event timestamps do not decrease; causal relationships and same-time domain phases hold in **raw append order**. |

An intentionally illegal recommendation is an expected negative result, not a successful drained run.

## T01–T10 expected scenarios

All times are in minutes and service intervals are half-open. A/B/C are the synthetic Model 0 stations; T03 and T08 use test-only packages while keeping the full managed registry in formal-entry checks.

| Case | Input and independently specified expectation |
| --- | --- |
| **T01** | u1=P1 at 0. A `[0,4)`, A→B travel `[4,5)`, B `[5,8)`, departure 8; no station wait. |
| **T02** | u1 and u2=P1 at 0, tied by rank. u1 A `[0,4)`, B `[5,8)`, departs 8; u2 waits 4 at A, A `[4,8)`, B `[9,12)`, departs 12. |
| **T03** | u1/u2/u3 each require **C only** and arrive at 0; C has two servers. u1/u2 C `[0,5)`, u3 C `[5,10)`; waits 0/0/5, departures 5/5/10, peak busy C=2. |
| **T04** | P3 initially permits A or B; after A it permits B or C. In a fresh negative run, recommending C before A raises an error: Completed remains empty and no trip, queue entry or visit starts. In a separate positive run, test route A→C→B is legal: A `[0,4)`, travel `[4,6)`, C `[6,11)`, travel `[11,12)`, B `[12,15)`, departure 15. |
| **T05** | u1=P1 at 0, u2=P2 at 4. u1 A `[0,4)`, enters B queue at 5, waits to 7, B `[7,10)`, departs 10; u2 B `[4,7)`, C `[8,13)`, departs 13. u1 cycle 10 = service 7 + travel 1 + wait 2. |
| **T06** | u1/u2/u3/u4=P1 at 0/1/4/4. At 4, complete and release u1 before admitting u3/u4; already waiting u2 starts A first. A intervals `[0,4)`, `[4,8)`, `[8,12)`, `[12,16)`; B `[5,8)`, `[9,12)`, `[13,16)`, `[17,20)`; departures 8/12/16/20. |
| **T07** | u1=P3 at 0: A `[0,4)`, B `[5,8)`, C `[9,14)`, departure 14. No new route or visit after final release. |
| **T08** | Test-only A visit: u1 at 0, u2 at 1. A `[0,4)` then `[4,8)`; u2 waits 3; departures u1@4 and u2@8. A stale duplicate release of u1 must leave u2's ownership intact. |
| **T09** | Cutoff `H=4`; u1/u2/u3=P1 attempt arrival at 3/4/5. Admit first two, reject u3. u1 A `[3,7)`, B `[8,11)`; u2 A `[7,11)`, B `[12,15)`. Departures 11/15; finally admitted=finished=2, active=0, all queues and resources empty. |
| **T10** | Two fresh T06 runs must emit identical **ordered actual domain traces** after excluding run ID/nondomain metadata; do not sort records. Departures remain 8/12/16/20. |

Mixed-source queue regression: rank-2 u2 starts a P1 trip at 0; rank-1 u1 enters on P2 at 5. Both reach B at 5. Phase 3 travel completions are u2 then u1, but Phase 4 queue entries are **u1 then u2**. B services start at 5 and 8, so waits are 0 and 3. The 38 original events remain in [the historical CSV](evidence/model0-fd71ade-events.csv) under case `mixed_B`.

## Status and provenance

| Evidence | Actual conclusion |
| --- | --- |
| **Student independent Gate 1, 2026-11-30** | The student reports that all Model 0 scenarios passed in Learning V2. This is the accepted project milestone **as reported by the student**. The independent console, environment details and raw event logs were **not written to this repository**; no such record is inferred from the development evidence below. No re-acceptance is requested here. |
| **Assistant-supported development check at `10ac833` (2026-11-24)** | Python 3.12.10, SimPy 4.1.2, pytest 9.2.0. The fixed [node selection](../tests/model0_acceptance_nodes.txt) gave **13 passed** (12 coordinated end-to-end checks plus one T08 component negative). Full `tests/` gave **178 passed, 2 failed**, exit 1; both failures are historical Native path diagnostics. Fourteen selected logs supplied 532 original EventRecords. This was not the student Gate 1 run. |
| **Earlier assisted check at `fd71ade` (2026-11-20)** | Coordinated suites: 154 passed, including 11 T01–T10 cases; full suite: **160 passed, 2 failed**, with the same two Native issues. The [CSV](evidence/model0-fd71ade-events.csv) holds 861 event rows from 21 logs. |

The `10ac833` evidence is preserved unchanged: [run manifest and file hashes](evidence/model0-20261124-checks.json), [ordered selected events](evidence/model0-20261124-entry-events.txt), and [full-suite console](evidence/model0-20261124-full-console.txt). Those captured outputs are dated development records; any old “Gate 1 open” wording inside them describes the status **at capture time**.

The two **Native SimPy historical failures** remain visible and have not been reclassified as passes:

1. At same-time A competition, reversing process creation order lets u2 start before rank-1 u1, violating the stable tie contract.
2. In Native T06 at t=4, u3/u4 ARRIVAL appears before u1 SERVICE_END and RESOURCE_RELEASE, violating the specified phase order, even though departure times match.

The packaged coordinated runner is the formal Model 0 path; Native execution remains a comparison prototype. These historical Native failures do not overturn the student's reported coordinated Gate 1 result. Station-level completion/release guards and original end-to-end assertions remain in the test suite; no test was removed or relaxed by this document consolidation.

## Model 1 and RQ2 verification boundary

Targeted development checks for the FCFS integration passed on Python 3.12 and SimPy 4.1.2. The six Model 1 checks covered a deterministic case for route, capacity, FCFS ties, inclusive cutoff and drain, exact fractional arrival times, replay of the default seed 42 day, and invalid admitted service inputs. The generated day produced 257 departures and 1,271 completed and released visits. The 53 selected Coordinator and station regression cases also passed.

On 2026-12-01, six additional generated days were run through `run_model1_fcfs` with the scenario defaults and the rates and seeds below. For each day, the event trace showed that every planned arrival was admitted and departed once. Every required patient–station visit entered the queue, started, completed and released capacity once, in that order. Station occupancy stayed within configured capacity and returned to zero.

| Arrivals/hour | Seed | Departures | Visits released | Patients still present after events at minute 480 | Minutes from cutoff to last departure |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 20 | 7 | 154 | 736 | 2 | 12.31 |
| 20 | 19 | 160 | 762 | 5 | 16.96 |
| 35 | 7 | 285 | 1,373 | 20 | 36.74 |
| 35 | 19 | 287 | 1,382 | 21 | 43.38 |
| 45 | 7 | 357 | 1,717 | 47 | 82.02 |
| 45 | 19 | 356 | 1,725 | 51 | 77.14 |

### Model 1 FCFS baseline experiment

On 2026-12-01 the runner at `3214b37` produced 90 distinct stochastic days, using seeds 1–30 at each of 20, 35 and 45 arrivals/hour. Each day starts empty, uses the configured routes, capacities, B0 behaviour and FCFS, and runs to drain. Across the 90 days, 24,348 patients completed 118,054 visits. Each rate has 30 independently seeded replications. Reusing the same seed labels across rates induces matching across demand scenarios.

The [trace audit](../src/health_exam_mas/model1_analysis.py) checks I1–I9 against raw append order on every day. It reconstructs station occupancy, eligible queues and FCFS selection at dispatch, patient states, visit identity and resource ownership, required exam order, travel and service intervals, admission and final drain. It checks timestamp, phase and within-phase order. Model 1 packages have empty hard-predecessor sets, so I4 checks route eligibility and the B0 recommendation at each visit. The negative hard-precedence case belongs to Model 0. The positive-duration service interval is half open. The audit also reconciles each patient's cycle with travel, service and waiting, total patient waiting with the integral of all queue lengths, total cycle time with the integral of the number in the centre, and busy interval sums with station occupancy integrals.

**Metric definitions.** For each admitted patient, total wait sums service start minus queue entry across all visits, including work after cutoff. Cycle runs from arrival to departure. The daily P95 uses linear interpolation among that day's patient totals. Station utilisation is 100 times busy server-minutes overlapping [0, 480) divided by (480 × configured capacity). Remaining patients are counted after all events at minute 480. Clearance is the positive part of last departure minus 480 minutes. Each day contributes one observation per metric. The summary gives the arithmetic mean, sample SD (29 degrees of freedom) and a two-sided Student t 95% confidence interval for the mean of 30 days. For P95, that estimand is the mean of daily percentiles.

**Results.** At 20, 35 and 45 arrivals/hour the daily mean patient waits averaged 0.81, 5.62 and 39.05 minutes. ECG had the highest operating-window utilisation at each rate (50.21%, 86.95% and 98.30%). These are simulated outcomes under uncalibrated scenario assumptions. External operating-data calibration and clinical validation remain open.

**Reproduction.** From the repository root, run `python experiments/model1_fcfs/run.py` with the project dependencies. Outputs are [patient measurements](../experiments/model1_fcfs/patients.csv), [daily results](../experiments/model1_fcfs/daily.csv) and [summary statistics](../experiments/model1_fcfs/summary.csv). The recorded run used Python 3.12 and SimPy 4.1.2. A replay reproduced all three CSV files byte for byte. Checks against all six previous verification rows matched at the recorded precision. Independent aggregation of the patient CSV reproduced the 90 daily patient summaries, and a separate Student t calculation reproduced all 39 summary rows.

Eight trace-analysis tests and six runner integration tests passed. The analytical fixture covers an FCFS tie with positive waiting, unequal patient waits, a service straddling cutoff, an exact-cutoff departure, a late rejection and early clearance. Mutated traces exercise the checker. Run `python -m pytest -q -o pythonpath=src tests/test_model1_analysis.py tests/test_model1_fcfs.py` to repeat them.

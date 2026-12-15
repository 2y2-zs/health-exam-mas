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

This section records the V1.0 development checks and frozen baseline. The Interim Poster uses the V1.1 Stage 6 archive documented below. Explored differences are FCFS scenario effects. A formal RQ2 policy comparison remains pending.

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

## Model 1 V1.1 verification and experiment plan

**Stages 1–2 checked on 2026-12-02. Stage 3 spatial and Stage 4 performance checks completed on 2026-12-03.** The 90-day V1.0 results above remain associated with their recorded code revision. E1 and E2 cover software verification. Stages 3–4 supply the E2 single-patient reference and full-centre conservation checks. The [Stage 5 gate](#stage-5-verification-gate) records the completed steady-state benchmarks. The Stage 6 record below covers E3 and E4. RQ2 remains pending. The definitions and versioned rules are in [MODEL_SPEC.md](MODEL_SPEC.md#model-1-v11-accepted-fcfs-baseline). E1 and E2 are prerequisites for interpreting E3 and E4.

### E1 — Specification and input verification

- Apply I1–I9 to raw V1.1 traces. Verify actual-route eligibility and B0 agreement at each recommendation, per-visit ownership and durations, station FCFS ordering at ties, work conservation, timestamps and phases, inclusive admission cutoff and complete drain. Exercise exact-H and after-H attempts, an empty day, and concurrent arrivals, releases and travel completions. A zero-time entry leg must preserve same-time causal order.
- Check the four distinct required sets and their probability mass. Use deterministic threshold cases plus independent-day samples to check the package frequencies, XR and US marginals, sex mix and conditional US means against their generating specification. Verify rank/ID stability and exclusion of optional exams absent from the assigned package.
- Check R0's filtered sequence, R1's first BD and random eligible suffix, and R2's eligibility from the first draw. With an empty graph test a small package against enumerated permutation probabilities. Use synthetic predecessor fixtures to exercise a forbidden next visit, a cycle and an R1/BD conflict. Label these software fixtures separately from clinical assumptions.
- Test all hourly intensity integrals, bin boundaries and A2's flat tail. For each profile and level check over independent replicates that total count mean and variance target `8d`, hourly counts target rate × bin length and conditional event positions transform to ordered uniforms under the integrated intensity. Within a profile, unconditional disjoint-bin counts should be consistent with independence. Exact equality is expected for shared N **across** paired profiles, not for counts **between** their hourly bins.
- For each station and US sex stratum, check Gamma parameter conversion, positivity, mean and CV. Exercise unequal station CVs and a fixed uniform quantile. For stochastic frequency/moment checks specify sample sizes, tolerances or simultaneous uncertainty bands before running; record seeds, estimates and discrepancies. Exact arithmetic/input contracts and stochastic diagnostics require different checks.
- Compare all 36 directed time entries against P11 Table 11, including the six zeros. Verify a reversed asymmetric pair (BD→ECG 0.47, ECG→BD 0.44), an optional-exam shortcut using its direct entry, and every realised leg against its logged duration. Check masked/reordered scenarios reuse the same per-patient/per-station marks. Check repeat serialisation/replay and scenario-order independence. For A0/A1/A2 at common demand and seed, compare IDs, count, marks, route, leg durations and service inputs exactly; replay should reproduce the ordered trace for each individual profile.

#### Stage 1 development check (2026-12-02)

Run `python -m pytest -q -o pythonpath=src tests/test_model1*.py`. Python 3.12.16, SimPy 4.1.2 and pytest 9.2.0 gave **75 passed** (28 Stage 1 cases and 47 existing Model 1 cases). The [Stage 1 tests](../tests/test_model1_v11.py) use synthetic precedence edges. They cover missing or unknown prerequisites, cycles, conflicts with BD-first or public order, and routes with missing, repeated or extra exams. All three route modes replayed the same ordered trace after regenerating or restoring the inputs. Each mode passed the existing raw I1–I9 audit with nonempty precedence constraints. A simultaneous-arrival fixture exercised FCFS rank ties at the inclusive cutoff, a late rejection and complete drain. An empty day produced no events.

The input-only diagnostics used the default HPP at 35/hour. For seeds 0–15, the 4,519 registrations yielded 1,393 core, 2,011 XR only, 474 US only and 641 with both optional exams. XR occurred in 2,652 registrations and US in 1,115. The F mark occurred 2,247 times. Conditional mean US needs were 11.3784 minutes (F, n=535) and 7.4299 minutes (M, n=580). Each deviation was within the prespecified five theoretical standard errors of its target. On core-only inputs for seeds 0–7 (2,311 registrations), all six R1 suffixes and all 24 R2 permutations occurred; counts per ordering ranged from 372 to 406 and 80 to 115 respectively, within the same binomial tolerance. These are generator diagnostics for project assumptions.

At seed 7, switching route modes preserved every service draw. Changing uptake to XR=0 and US=1 preserved marks, registration times and all shared visit draws. A separate V1.0 replay at 35/hour, seed 7 reproduced the archived daily row, including 285 admissions, 20 remaining at cutoff and 36.737621 minutes to clear. Comparing the Stage 1 branch with its base `43fe1f0` yielded identical V1.0 registration records, 1,373 service inputs and all 11,839 ordered event records. Historical Native Model 0 diagnostics are recorded above and were outside this run.

#### Stage 2 stochastic input checks (2026-12-02)

Run `python -m pytest -q -s -o pythonpath=src tests/test_model1*.py` from the repository root. Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, SimPy 4.1.2 and pytest 9.2.0 gave **117 passed** (42 [Stage 2 cases](../tests/test_model1_stochastic.py) and 75 existing Model 1 cases). The historical Native Model 0 diagnostics were outside this selection.

**Arrival diagnostics.** The fixed design used seeds 0–511 at each demand and paired A0, A1 and A2 within each seed. For n=512 and expected count μ, the tolerance for the daily or hourly mean was six times √(μ/n). For the daily sample variance it was six times √(μ/n + 2μ²/(n−1)). For nonzero disjoint hourly bins the diagnostic cutoff for absolute sample correlation was 6/√(n−1). Zero-intensity bins had to contain exactly zero arrivals. Ordered times were transformed back using independently specified hourly masses. The pooled uniform empirical CDF had to meet the Dvoretzky–Kiefer–Wolfowitz bound √[log(2/10⁻⁶)/(2N)], with N the total sample size at that demand.

| Demand/hour | Target daily mean and variance | Observed mean | Observed variance | Maximum uniform CDF discrepancy, all profiles |
| ---: | ---: | ---: | ---: | ---: |
| 20 | 160 | 159.902 | 170.268 | 0.00226 |
| 35 | 280 | 280.748 | 274.983 | 0.00214 |
| 45 | 360 | 360.516 | 317.808 | 0.00104 |

| Demand/hour | Profile | Observed mean registrations by hour, opening to cutoff | Largest absolute disjoint-bin correlation |
| ---: | --- | --- | ---: |
| 20 | A0 | 20.053, 20.068, 20.104, 20.037, 19.732, 20.154, 19.730, 20.023 | 0.1062 |
| 20 | A1 | 34.352, 31.615, 25.680, 19.809, 17.107, 14.137, 11.453, 5.750 | 0.0780 |
| 20 | A2 | 49.299, 70.279, 29.582, 10.742, 0, 0, 0, 0 | 0.0748 |
| 35 | A0 | 35.203, 35.293, 35.025, 34.908, 35.223, 35.320, 35.098, 34.678 | 0.1038 |
| 35 | A1 | 60.430, 55.137, 44.639, 35.688, 30.160, 24.926, 19.889, 9.881 | 0.0923 |
| 35 | A2 | 86.432, 123.646, 52.277, 18.393, 0, 0, 0, 0 | 0.0495 |
| 45 | A0 | 44.863, 45.080, 45.436, 44.910, 45.098, 44.895, 45.047, 45.188 | 0.1279 |
| 45 | A1 | 77.135, 71.168, 57.645, 45.160, 38.299, 32.502, 25.850, 12.758 | 0.1125 |
| 45 | A2 | 110.779, 158.330, 67.262, 24.145, 0, 0, 0, 0 | 0.1028 |

**Service diagnostics.** Seeds 0–31 at 35/hour yielded 9,014 patient plans. Station CVs were deliberately unequal in this input fixture. For target mean m, CV v and stratum size n, the predeclared tolerances were six times mv/√n for the mean and six times v√[(1+v²)/(2n)] for the sample CV (Gamma delta-method approximation). All durations were positive and every stratum met both tolerances.

| Station / sex | Visits | Target mean (min) | Observed mean (min) | Target CV | Observed CV |
| --- | ---: | ---: | ---: | ---: | ---: |
| BD | 9,014 | 0.80 | 0.79896 | 0.1 | 0.10186 |
| ECG | 9,014 | 3.00 | 3.01161 | 0.2 | 0.20056 |
| IM | 9,014 | 1.25 | 1.24355 | 0.4 | 0.39778 |
| OPH | 9,014 | 1.30 | 1.30162 | 1.0 | 1.00465 |
| XR | 5,347 | 1.00 | 1.00182 | 0.2 | 0.19526 |
| US / F | 1,098 | 11.37 | 11.38946 | 0.4 | 0.40570 |
| US / M | 1,214 | 7.32 | 7.15463 | 0.4 | 0.41113 |

**Matching and replay.** At 35/hour and seed 7, all three profiles shared 317 patients, ordered quantiles, marks, packages, routes and visit inputs. Each profile's restored day reproduced its own full FCFS event sequence and passed the I1–I9 trace audit through drain. Changing only ECG CV retained every visit quantile and all other service durations. Route and uptake changes preserved shared visits. The Stage 1 seed-7 JSON and ordered event fingerprints matched the parent commit `8d6c073`; the V1.0 archived daily-row regression passed. These checks assess the software against its generating assumptions. Calibration to operational data remains open.

#### Stage 3 spatial checks (2026-12-03)

The [spatial tests](../tests/test_model1_spatial.py) checked all 36 labelled cells against a separate transcription of P11 Table 11, including all six zeros, BD→ECG = 0.47 and ECG→BD = 0.44 minutes. Checks covered malformed matrices, conflicting versions, the T0 switch and inconsistent stored legs. At 4 patients/hour, seed 9, the Stage 3 R0, R1 and R2 traces each passed I1–I9 through drain. Travel starts and ends were compared for every visit with the independently transcribed direct time. Each JSON replay reproduced the ordered trace.

**Single-patient reference.** The production FCFS runner replayed a synthetic male, all-six-exam R0 plan from registration at minute 475. Each observed phase-3 travel interval and service release matched the hand timeline below within 1e−10 minutes. Queue entry and service start coincided at the end of each trip.

| Destination | Travel start | Travel end / service start | Service release |
| --- | ---: | ---: | ---: |
| BD | 475.00 | 475.00 | 475.80 |
| ECG | 475.80 | 476.27 | 479.27 |
| IM | 479.27 | 479.40 | 480.65 |
| OPH | 480.65 | 480.79 | 482.09 |
| XR | 482.09 | 482.45 | 483.45 |
| US | 483.45 | 483.85 | 491.17 |

Observed totals were 14.67 min in service, 1.50 min travelling and zero waiting. The cycle was 16.17 min, with one patient present at cutoff, departure at minute 491.17 and clearance 11.17 min after cutoff. A separate core + US fixture travelled BD→ECG across cutoff (479.80–480.27), skipped XR, took the direct OPH→US leg (0.17 min) and drained. In the FCFS tie fixture an ECG service released at minute 61.47 when two BD transfers arrived. Both entered the queue before dispatch and the lower registration rank received the available slot. The same tie also passed with a synthetic zero-minute transfer.

**Matching and regression.** The T0/T1 pair retained identical stochastic inputs. A0/A1/A2 and a change to US CV retained identical travel paths. Route and package changes altered paths only where the patient's ordered route changed. Both Stage 2 and Stage 3 rejected conflicting external centres, including on empty days. V1.0 reproduced its archived seed-7 daily row. Stage 1 retained its input/event fingerprints. The Stage 2 seed-7, 35/hour JSON and all 13,247 ordered events matched fingerprints captured at parent commit `8dd5cc7`.

`python -m pytest -q -o pythonpath=src tests/test_model1*.py` gave **140 passed** (23 new, 117 existing). The targeted shared Coordinator checks gave **32 passed** (89 deselected) with `tests/test_model0_ab_coordinator.py -k '(register_travel or start_next_travel or commit_due_travels or phase5_dispatch_merges_same_time_arrival_and_continuation) and not run_coordinated'`. The two previously documented Native Model 0 diagnostics were outside these runs.

#### Stage 4 performance checks (2026-12-03)

The [performance tests](../tests/test_model1_performance.py) use the production runner and the shared raw-order I1–I9 audit. The calendar integrates post-bucket census, waiting patients and busy servers over positive-length intervals. Separately, each patient's audited sequence supplies cycle, queue-entry/start and service start/end intervals. An endpoint sweep checks the three state counts on each interval, reporting the first differing field and time interval. Full-day integral comparisons use 1e−8 absolute and 1e−9 relative tolerance, and individual cycle decompositions use 1e−9 absolute and relative tolerance. Counts, identities and event ordering are exact. Hand-computed Stage 4 quantities use 1e−9 absolute and 1e−12 relative tolerance in the reported units.

| Synthetic fixture | Population integral = summed cycles (patient-min) | Queue integral = summed waits (patient-min) | Busy integral = summed services (ESU-min) | Operating + after-cutoff ESU-min |
| --- | ---: | ---: | ---: | ---: |
| Stage 3 single patient, R0/T1, registration at 475 | 16.17 | 0.00 | 14.67 | 4.40 + 10.27 |
| Five core patients at 59, three parallel BD servers | 56.05 | 14.60 | 37.75 | 37.75 + 0.00 |
| Three core patients at 478, T0, ECG entries exactly at H | 32.95 | 4.30 | 19.65 | 3.00 + 16.65 |

The single-patient cycle includes 1.50 min of travel and clearance was 11.17 min. In the five-patient fixture the persistent BD queue peaked at two. Its area was 2 patient-minutes in each of the first two hours. All five BD visits entered in hour one, including the two full 2-minute waits that ended in hour two. In the T0 cutoff fixture, all three ECG entries fell into the after-cutoff group, with mean wait 1.00 and P95 2.70 min. The centre cleared in 10.55 elapsed minutes while resources performed 16.65 ESU-minutes of after-cutoff work. Separate fixtures checked parallel services straddling H, a patient travelling at H, empty days, unvisited stations and empty package groups.

For the hand sample of defined daily estimates 1, 2, 3, the observed mean was 2, sample SD 1 and t interval [−0.484138, 4.484138] (df=2, half-width 2.484138). A fourth undefined estimate was excluded. For within-key differences 2, 4, 6 and one undefined pair, the mean was 4, SD 2 and interval [−0.968275, 8.968275]. Checks also covered linear daily P95 before aggregation, near-zero means, insufficient days, reversed input order and rejection of incomplete or inconsistent pairs.

`python -m pytest -q -o pythonpath=src tests/test_model1*.py` gave **157 passed** (17 new Stage 4 checks, 140 existing Model 1 checks). At 35/hour and seed 7, the V1.0 projection reproduced all 13 archived daily metric fields and all 285 patient rows at CSV precision. Its utilisation projection retains the historical summation order. The two historical Native Model 0 diagnostics were outside this selection.

### E2 — Analytical benchmarks

1. **One deterministic patient.** Use the actual V1.1 runner, all six exams, R0, registration at 475 min and service durations fixed at the station means with male US. In route order, total service is 14.67 min and the five directed legs sum to 1.50 min. Expect zero wait, cycle 16.17 min, final departure at 491.17, one remaining at H and clearance 11.17 min. Compare the full visit sequence and interval endpoints as well as the totals. The [Stage 3 reference fixture](#stage-3-spatial-checks-2026-12-03) now supplies this evidence.
2. **Isolated M/M/1 and M/M/2.** Bind one required exam, zero travel, HPP arrivals, exponential IID service (Gamma CV = 1) and c identical permanent ESUs to the production station selection, capacity grant, release and coordinator path. Use a benchmark observation horizon independent of the centre's 480-minute rule. Only the arrival window, input distributions and station registry are fixture settings. A second implementation of a queue cannot establish agreement of the production path. Use independent replications, discard a predeclared warm-up, integrate occupancy over a fixed measurement window and follow its arrival cohort until served. Keep arrivals on during measurement. Test warm-up/horizon sensitivity before interpreting residuals.
3. **Theoretical targets.** For rates per minute with `ρ = λ/(cμ) < 1`, put `a = λ/μ`, `b = a^c / (c! (1−ρ))` and Erlang-C delay probability `C = b / (Σ[k=0..c−1] a^k/k! + b)`. Compare simulated wait with `Wq = C/(cμ−λ)`, queue length with `Lq = λWq`, cycle with `Wq + 1/μ` and utilisation with ρ. For (c, λ, μ) = (1, 0.5, 1) expect Wq = 1 min, Lq = 0.5 and utilisation = 0.5. For (2, 1, 1) expect Wq = 1/3 min, Lq = 1/3 and utilisation = 0.5. Report estimate, theory, deviation and replication CI. Predeclare numerical equivalence margins and precision before the benchmark; wide intervals imply inconclusive agreement. These formulas apply to the isolated stable queue. [Queueing formulas](https://allabur.web.upv.es/en/sheet-queueing.html)
4. **Full-centre identities.** Over the empty-to-empty day, independently integrate patient population, station queue lengths and busy servers. Their integrals must equal summed patient cycles, summed visit waits and summed service durations, respectively. Check each patient's cycle decomposition and each station's busy minutes before plus after H against total service. At H, active patients must equal admissions through H minus departures through H. Test clipped intervals and hour boundaries with known events. State floating-point tolerances and retain the first discrepant interval or event.

#### Stage 5 fixed analytical benchmark protocol

Fixed before formal sampling on 2026-12-03. Use 384 independent replications per queue, seeds 51001–51384 inclusive. Namespace the arrival and service streams separately by queue and seed. Start empty and simulate HPP arrivals continuously through minute 2350, then drain. The primary measurement window is [100,1600). Two predeclared sensitivity windows on each same path are [200,1700) (double warm-up, same length) and [100,2350) (same warm-up, longer observation). Stop intake only at the last endpoint. Under non-preemptive FCFS, later arrivals cannot overtake an already registered cohort member in this single-station fixture. Follow each arrival cohort through its last completion. Integrate occupied servers and waiting patients on each fixed window; divide busy-server minutes by servers × window length.

For each queue, window and metric, use equally weighted replicate estimates, sample SD and a two-sided pointwise Student-t 95% interval (383 df). The project equivalence margin is ±5% of the independently calculated theoretical value. Require a half-width at most 3.5% of the target as well as an interval entirely inside the equivalence band for **Passed**. A precise interval wholly outside the band is **Failed**. Other cases are **Inconclusive**. Require all four metrics in both queues and all three windows to pass for the analytical gate. Sensitivity windows are paired views of the same replications and do not add independent observations. No pilot or sequential sample-size adjustment.

The [benchmark program](../experiments/model1_verification/benchmark.py) uses a one-exam package, one FCFS station and the normal Model 1 runner, Patient Agent, CoordinatedStation and MultiStationCoordinator. The entry leg takes zero minutes; the sole release ends the visit and the patient departs. HPP inter-arrivals and independent inverse-Gamma service needs (mean 1 min, CV 1) are materialised before dispatch. The station uses its existing unbounded queue, resource grants and releases. Occupancy and queue integrals include work carried into a window. Cohort times follow raw queue-entry, grant and departure records, including departures after the window. The analytic calculation uses Erlang C and the supplied rates only.

| Queue | Metric | Target | Estimate | Replicate SD | Absolute error | Relative error (%) | 95% CI | Half-width |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| M/M/1 | Wq (min) | 1.000000 | 1.009111 | 0.208640 | 0.009111 | +0.911 | [0.988177, 1.030045] | 0.020934 |
| M/M/1 | Lq (patients) | 0.500000 | 0.507179 | 0.113417 | 0.007179 | +1.436 | [0.495799, 0.518559] | 0.011380 |
| M/M/1 | Cycle (min) | 2.000000 | 2.008374 | 0.231816 | 0.008374 | +0.419 | [1.985115, 2.031634] | 0.023259 |
| M/M/1 | Utilisation (fraction) | 0.500000 | 0.500948 | 0.026120 | 0.000948 | +0.190 | [0.498327, 0.503569] | 0.002621 |
| M/M/2 | Wq (min) | 0.333333 | 0.333642 | 0.060535 | 0.000309 | +0.093 | [0.327568, 0.339716] | 0.006074 |
| M/M/2 | Lq (patients) | 0.333333 | 0.334292 | 0.064544 | 0.000959 | +0.288 | [0.327816, 0.340768] | 0.006476 |
| M/M/2 | Cycle (min) | 1.333333 | 1.334402 | 0.076336 | 0.001068 | +0.080 | [1.326742, 1.342061] | 0.007659 |
| M/M/2 | Utilisation (fraction) | 0.500000 | 0.500478 | 0.018006 | 0.000478 | +0.096 | [0.498671, 0.502284] | 0.001807 |

All eight primary intervals met both criteria. With longer warm-up, mean Wq was 1.004961 min (M/M/1) and 0.331839 min (M/M/2). With longer measurement it was 1.009873 min and 0.333360 min respectively. All 16 sensitivity assessments also passed. Across all 24 estimates, the largest absolute relative error was 1.52% or less and the largest half-width was 2.28% or less of its target. [All targets, estimates, SDs, errors, intervals, half-widths and assessments](../experiments/model1_verification/summary.csv) · [2,304 replicate/window records](../experiments/model1_verification/replications.csv).

### Stage 5 verification gate

**E1 Passed. E2 Passed.** At the 2026-12-03 development gate the coordinated V1.1 baseline meets the prerequisites to enter E3/E4. These results establish software conformance and consistency with two stable, isolated FCFS queues. Calibration and external validation against daily-centre operational data remain open.

| E1 rules | Coverage rerun in the full suite | Status |
| --- | --- | --- |
| V11-01 | Six P11 capacities, unconditional station means, both US conditional means, resource bounds and ownership. [Gate fixtures](../tests/test_model1_verification_gate.py) | Passed |
| V11-02, 03, 04 | Patient marks, four packages and marginals, stable ranks, permutations, R0/R1/R2 eligibility, invalid and cyclic constraints. [Stage 1](#stage-1-development-check-2026-12-02) | Passed |
| V11-05, 06 | HPP/NHPP totals, bins, zero-intensity tail, paired quantiles, Gamma station/sex parameters, moments and CV treatments. [Stage 2](#stage-2-stochastic-input-checks-2026-12-02) | Passed |
| V11-07, 08, 09 | Directed legs, B0, FCFS ties and work conservation, raw event phases, inclusive cutoff and drain. [Stage 3](#stage-3-spatial-checks-2026-12-03) | Passed |
| V11-10 | Matched inputs across profiles and treatments, schema round trips, configuration conflict rejection and version-specific replay. Stages 1–3 and the integrated fixtures below. | Passed |
| V11-11 | Daily, subgroup, hourly and post-cutoff measures, persistent queues, day-weighted and paired inference. [Stage 4](#stage-4-performance-checks-2026-12-03) | Passed |

**Integrated six-station days.** Each fixture regenerated byte-identical DayInputs JSON, restored it, reproduced the complete ordered event trace and ran the Stage 4 analysis with the applicable I1–I9 checks, independent state reconstruction and time integrals through drain. Default US uptake is 25% and default CV is 0.2; the stressed configuration used US uptake 75%, ECG/US CV 0.4 and IM CV 0.1. The empty fixture used US uptake 75%.

| Seed | Demand/hour, arrival, route, travel | Admitted = completed | Released visits | Remaining at 480 | Clearance (min) | Ordered events |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 901 | 20, A0, R0, T0 | 160 | 767 | 4 | 18.12882 | 6,616 |
| 902 | 35, A1, R1, T1 | 273 | 1,315 | 2 | 16.89368 | 11,339 |
| 903 | 45, A2, R2, T1 (stressed) | 330 | 1,762 | 31 | 45.17772 | 15,086 |
| 904 | 0, A2, R1, T1 | 0 | 0 | 0 | 0 | 0 |

**Gate classifications.** The complete project suite returned **342 passed, 2 failed** (exit 1). Both failures are **Historical known issue**: Native same-time A competition starts u2 before u1, and Native T06 appends u3 ARRIVAL ahead of u1 SERVICE_END at t=4. Both exact test IDs and assertion differences match the [historical console](evidence/model0-20261124-full-console.txt). **Failed** among new coordinated checks: zero. **Inconclusive** among the predeclared benchmark comparisons: zero. **Not applicable**: steady-state M/M/c theory for the transient six-station centre and patient-level averages on an empty day. Existing Stage 3 single-patient and Stage 4 time decomposition, population, waiting, busy-server and cutoff-split conservation tests all passed again. No simulation or analysis change was required.

**Historical replay.** The unchanged V1.0 experiment ran at 20/35/45 per hour, seeds 1–30, in a temporary output directory. All three regenerated files matched the archived CSVs byte for byte. The V1.1 Stage 1 and Stage 2 JSON and event fingerprints passed their existing parent-revision tests. The T0 and T1 gate fixtures at seeds 901 and 902 also matched both JSON and event fingerprints obtained independently from Stage 3 commit `e3319c6`, before the Stage 4 analysis extension.

| V1.0 file | Data rows | SHA-256, identical for archive and temporary output |
| --- | ---: | --- |
| daily.csv | 90 | `f5ba8ad68db66377253e20ae8af1f5a3c7165d85f69302faa732f73e099119e7` |
| patients.csv | 24,348 | `42b8d63df03215a52fbdab9ddf40af3abd7520ae852fe011d2a96e9d30a06e35` |
| summary.csv | 39 | `15e546aeb2632e8382558c8e38f719cb04693a3743853e176ff8ca8cee23eb90` |

**Reproduction.** Python 3.12.16, SimPy 4.1.2, NumPy 2.3.5, SciPy 1.17.0 and pytest 9.2.0. From the repository root with these dependencies installed:

```sh
export PYTHONPATH="$PWD/src"
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 OPENBLAS_NUM_THREADS=1
python -B -m pytest -q -p no:cacheprovider
# Run these separately after pytest reports the two known Native failures.
out=$(mktemp -d)
python -B experiments/model1_verification/benchmark.py --out "$out/mm" --workers 6
cmp "$out/mm/summary.csv" experiments/model1_verification/summary.csv
cmp "$out/mm/replications.csv" experiments/model1_verification/replications.csv
cp experiments/model1_fcfs/run.py "$out/run.py"
python -B "$out/run.py"
for file in daily.csv patients.csv summary.csv; do
    cmp "$out/$file" "experiments/model1_fcfs/$file" || exit 1
done
```

### E3 — Exploratory FCFS baseline

Cross A0 and A1 with 20, 35 and 45 patients/hour, giving **6 scenarios × 30 independent replicate days = 180 planned runs**. Use R1, B0, FCFS, the default package mix and capacities, station CVs of 0.2, directed P11 travel and H = 480 throughout. Match A0 and A1 within each demand/replicate. Record realised volume, input and configuration identifiers, seed, invariant results, patient/visit summaries and the daily outcomes before summarising scenarios.

### E4 — Exploratory sensitivity analysis

Use the E3 A1/35 reference run for each replicate. Independently change **one factor** per row and share the corresponding reference inputs. Each row has 30 planned days.

| Scenario | Single change from A1/35/R1 |
| --- | --- |
| Arrival concentration | A2 with the same daily population and non-arrival inputs |
| Common route | R0 |
| Free legal route | R2 |
| US uptake 50% | Keep XR at 60%. Under independent optional-exam marks, shares (core, XR only, US only, both) = (20, 30, 20, 30)% |
| US uptake 75% | Keep XR at 60%. Shares in the same order = (10, 15, 30, 45)% |
| Low variability | Set CV = 0.1 at all stations, retaining means |
| High variability | Set CV = 0.4 at all stations, retaining means |
| Uniform travel | Set every distinct inter-station leg to 1 min; retain zero entry travel |
| Extra ECG capacity | Set ECG capacity to 3 ESUs |

**9 additional scenarios × 30 = 270 planned runs.** Together E3 and E4 specify 450 exploratory scenario-days. The 30 A1/35 reference days are already counted in E3. For each contrast compute the change within replicate first and summarise the 30 paired differences. Label any estimates as FCFS scenario effects and record which fields changed. External calibration and RQ2 queue-policy comparisons remain separate future work.

### Stage 6 execution record

The FYP exploratory runs used Stage 5 model revision `8e8c99fdf7c80dafd83dba6888293097041e5d0e`. The Interim Poster uses the results archived at `c2a261f07c9344da8cc0ffbd6ab1ffa0c20d541e`. E3 ran 180 scenario-days and E4 ran 270. Each scenario used seeds 61000–61029, allocated before running. All 450 raw traces passed the production I1–I9 and full-centre conservation audit and drained completely. The archives contain 124,016 patient records and 607,872 completed visit records across scenarios, including matched populations. All 360 planned contrast-day pairs passed the matched-input checks. These are assistant-supported development and experiment checks.

The archive contains the [scenario settings](../experiments/model1_v11/results/scenarios.csv), [450 daily system records](../experiments/model1_v11/results/daily.csv) with input/configuration hashes and audit status, [equal-day summaries](../experiments/model1_v11/results/summary.csv), [paired summaries](../experiments/model1_v11/results/paired_summary.csv) and [360 individual primary differences](../experiments/model1_v11/results/primary_pairs.csv). Each scenario ZIP contains the exact versioned input JSON, patient and visit CSVs and full daily tables for every seed. The generating rules and input provenance are defined in [MODEL_SPEC.md](MODEL_SPEC.md). These are synthetic FCFS scenario estimates with no external calibration.

For the primary outcome (daily mean total wait per patient, minutes), A0/A1 means at 20, 35 and 45 patients/hour were 1.48/3.13, 7.09/39.32 and 37.89/103.45. At 35/hour, A2 increased waiting by 112.87 minutes (paired 95% CI 109.64 to 116.11) and a third ECG ESU reduced it by 18.84 (paired change −18.84, CI −21.17 to −16.50). Full estimates, including comparisons whose intervals span zero, are in the paired summary. Each interval uses daily values or within-seed differences. The intervals are pointwise.

Reproduce from the repository root with Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0 and SimPy 4.1.2. Supply a new output directory. To verify and summarise saved archives independently of simulation, run only the second command against a copy of the results directory.

```sh
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 python experiments/model1_v11/run.py --out /tmp/stage6-replay --workers 6
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 python experiments/model1_v11/summarise.py --out /tmp/stage6-replay
```

### Stage 7 student acceptance

On 2026-12-15 the student confirmed completion of independent acceptance. This closes V1.1 development. The counts above describe the archived development and experiment checks. The student confirmation supplies the Stage 7 outcome.

The formal FCFS baseline for Model 2 and Model 3 uses the source and design rules at `8e8c99f` and the scenario definitions, execution scripts and results at `c2a261f`. E3/E4 remain exploratory estimates for the specified synthetic scenarios. External calibration and validation remain open.

### Precision for a subsequent formal experiment

Use exploratory between-day variance to plan a fixed formal replication count. For a scenario mean daily total wait, let pilot mean and sample SD be `m` and `s`; the proposed relative half-width target is `t_(0.975,n−1) s/√n ≤ 0.10 × |m|`. Start with the pilot estimates, solve iteratively for integer n and use the largest required n across scenarios that must share a matched design. Use fresh independent replicate IDs for the formal sample, keeping scenario pairs together. Report the achieved interval and precision alongside the planned value. Day-level t inference requires independent replications, finite variance and an adequately behaved sampling distribution. Inspect skew and outliers and expand the design if the approximation is inadequate. Relative precision is undefined at zero and unstable near zero; agree an operationally meaningful absolute half-width in minutes before formal sampling in those cases. For a paired contrast plan using the SD of within-pair differences and a predeclared absolute precision if the contrast can be near zero. The 10% target applies to the primary mean, not every secondary outcome or simultaneous comparison.

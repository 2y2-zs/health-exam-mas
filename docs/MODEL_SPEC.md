# Simulation model specification

This is the current technical contract. [RESEARCH.md](RESEARCH.md) contains the research questions, literature and evidence labels; [VERIFICATION.md](VERIFICATION.md) contains the verification cases and recorded results. Time is measured in **minutes**.

## Agents and decision boundaries

- **Patient Agent:** owns required and completed examinations, package and attributes, lifecycle state, location and at most one active visit. Its observations and actions must be explicit. B0 accepts a legal routing recommendation; more complex behaviour is optional.
- **Station Agent:** owns one waiting list, parallel resource capacity, visit/token identity, service start/completion and release. It is the single authority for queue membership and service selection. FCFS selects the earliest **station queue entrant**, with stable patient rank for equal timestamps. A native SimPy Resource queue must not compete with the station's selection list.
- **Routing/Flow mechanism:** chooses the next eligible station, independently of which patient a station serves next. A fixed route is a policy ordering; only separately declared hard predecessors constrain legal order.
- **Coordinator/SimPy:** SimPy advances time. The coordinated implementation commits domain actions in the specified phases, independently of native callback insertion order. Engine process state and domain Patient Agent state are distinct.

In Model 0, fixed Routing uses the patient's required/completed examinations and hard predecessors; it does not consult queue lengths or future service realizations. Any later patient or policy observation of station wait, queue length or expected service time must be specified before use.

A future Queue Scheduling Policy may replace the station's selection rule using permitted observations. It must define decision time, information, tie rule, non-preemption and Resource interaction; future realized random service durations are unavailable. The station keeps sole ownership of queue and release. RQ2 comparisons hold routing, patient inputs and resources common. SPT, LST and SERPT remain **candidates**, not implemented policy decisions.

## Model 0: synthetic verification fixture

These values were designed to make software traces hand-checkable. They are **not** measured medical or hospital values.

| Station | Parallel capacity | Deterministic service time |
| --- | ---: | ---: |
| A | 1 | 4 |
| B | 1 | 3 |
| C | 2 | 5 |

Directed travel: A↔B = 1, B↔C = 1, A↔C = 2; same station and entry-to-first-station = 0. Arrivals and intake cutoff are specified per case. Each station has homogeneous servers and a single unbounded waiting queue. Service is non-preemptive; an idle server dispatches immediately. Breaks, failures, cleaning, shared staff and overtime restrictions are omitted.

| Package | Required examinations (set) | Default fixed route | Hard predecessors |
| --- | --- | --- | --- |
| P1 | {A, B} | A→B | None |
| P2 | {B, C} | B→C | None |
| P3 | {A, B, C} | A→B→C | A before C only |

For patient `i`, `Remaining = Required − Completed` and `Eligible = {j ∈ Remaining : Pred(j) ⊆ Completed}`. For P3, A and B are eligible initially; after A, B and C are eligible. Thus **A→C→B is legal** even though the default route is A→B→C. A fixed route must be a no-duplicate permutation of the required set and obey hard predecessors. Reject an illegal recommendation before travel or queue entry. If work remains but no station is eligible, raise a configuration/state error.

### Patient lifecycle and accounting

`ARRIVED → NEEDS_ROUTING → DECIDING → TRAVELLING → WAITING → IN_SERVICE → (NEEDS_ROUTING or FINISHED)`.

Admission occurs once. Zero-time routing/decision occupies no resource; travel reserves neither a queue place nor a server. Queue entry occurs after travel completion. `station_wait = SERVICE_START − QUEUE_ENTRY ≥ 0`; travel is accounted separately. Each successful visit has a unique `(patient_id, station_id, visit_id)`, one queue entry, service start, completion and release. A patient has at most one active visit or resource token and completes each required examination at most once. Service occupies the half-open interval `[start, end)`, so capacity released at `t` can serve another patient at `t`.

Completion, state update and release are committed coherently before a continuing patient requests another route. The Station Agent alone releases the token, and repeated completion, entry or release is rejected. FINISHED requires all required tests completed and no outstanding request or token; final departure follows release.

### Same-time domain order

| Phase | Action at simulated time `t` |
| ---: | --- |
| 0 | Record all due service completions. |
| 1 | Release those resources; commit completed tests, clear visits and update patient states. |
| 2 | Process admission attempts. An arrival at `t = H` is admitted; one after the intake cutoff `H` is rejected. |
| 3 | Commit due positive-duration travel first; then route new arrivals and complete their zero-time entry travel; then record departures and plan onward travel after Phase 1 release. Use stable patient rank within each group. |
| 4 | Collect all patients ready to queue, then commit station queues in A, B, C order by `(queue_entry_time, patient_rank)`, with patient ID as equal-rank fallback. Existing waiters retain their places. |
| 5 | Dispatch available capacity FCFS and record service starts. |

This order is a **project design rule** for deterministic domain events, not a claim that SimPy natively has six global phases. Emit logs in actual commit order; never sort a trace to conceal a phase violation. The formal Model 0 path is the packaged `MultiStationCoordinator.run()` with A/B/C. Native patient-process/Resource execution is retained as a historical comparison prototype, with its two known same-time failures documented in [VERIFICATION.md](VERIFICATION.md).

Intake closes after all registered admission attempts are considered; already admitted patients may complete after `H`. Run until every admitted patient is FINISHED and all queues/resources are drained. An empty SimPy event queue alone does not prove a successful drain; detect stalled patients.

### Preflight and trace contract

Before processing, check unique station/patient IDs, valid positive capacities and service durations, finite nonnegative travel and arrival times, packages scoped to configured stations, unique route coverage, acyclic in-scope hard predecessors and compatible fixed routes. Registration must reject a past arrival without consuming its patient ID. A valid arrival after cutoff is still an admission attempt. Check recommendations again at runtime.

An audit log records at least `sim_time`, domain `phase` or equivalent order marker, `sequence_id`, `patient_id`, `station_id`, `visit_id`, `event_type`, previous/new state, recommended/chosen station, resource token/server ID where applicable, and `run_id`. Preserve append order. Exclude only `run_id` and nondomain metadata from reproducibility comparisons. [I1–I9](VERIFICATION.md#model-0-invariants) apply at domain commit boundaries.

## Model 1 V1.0: selected experimental scenario

Model 1 extends the coordinated FCFS/B0 baseline to six stations, heterogeneous packages, stochastic arrivals and service needs. The scenario is **literature-informed but not calibrated to a daily centre**. The six labels, reported rooms/devices and mean times come from Lv et al. [P11](RESEARCH.md#literature-register), a **batch centralized** case with small service samples. Treating reported room/device counts as simultaneously staffed capacity is a project adaptation.

| Station | Capacity | Mean service time in minutes |
| --- | ---: | ---: |
| US (ultrasound) | 4 | Male 7.32; female 11.37 |
| ECG (electrocardiography) | 2 | 3.00 |
| BD (blood draw) | 3 | 0.80 |
| IM (internal medicine) | 1 | 1.25 |
| XR (X-ray) | 1 | 1.00 |
| OPH (ophthalmology) | 1 | 1.30 |

The remaining V1.0 settings are **uncalibrated experimental assumptions**, selected for a reproducible baseline and later sensitivity checks:

| Input or rule | Current setting | Limit |
| --- | --- | --- |
| Packages | P1 = BD, ECG, IM, OPH (40%); P2 = P1 + XR (35%); P3 = P2 + US (25%) | Project-defined sets and shares; not a published package mix. |
| Sex | Male/female 50:50 | Scenario assumption; used for US mean. |
| Arrival | Homogeneous Poisson, default 35 patients/hour; 20 and 45/hour demand scenarios | Not inferred from the batch case or a daily-centre arrival record. |
| Service duration | Gamma with station/sex mean above and CV = 0.2 | Variance and distribution are assumed, not estimated from P11. |
| Travel | Entry to first station = 0; each inter-station move = 1 | Deliberately simple, symmetric assumption. P11 Table 11 is not copied. |
| Routing | BD→ECG→IM→OPH→XR→US, skip absent items; no hard predecessors declared | Fixed project flow, not clinical precedence advice. |
| Behaviour and queue | B0 compliance; FCFS at each station; patient rank by registration order | Baseline design. Other policies and behaviour remain undecided. |
| Intake | Admit through minute 480 inclusive, then drain all admitted patients | Experimental admission horizon, not verified opening hours. |

The 20/35/45 rates are scenarios, not observed workloads. A first-order load screen is `ρ_j = λ × Pr(package uses j) × mean_service_j / capacity_j`, with consistent time units. For example, ECG's offered load at 35/hour is 0.875 and at 45/hour is 1.125, assuming all packages include ECG. This is a planning calculation, not a simulation result or proof of stability.

**Implemented on `model1/v1.0`:** `model1_config.py` defines this configuration; `model1_inputs.py` generates a reusable `DayInputs` containing Poisson arrival records, package and sex draws, and one Gamma service duration per `(patient_id, station_id)`. Separate seeded streams make matched inputs possible across future policies. **Not yet implemented:** a complete six-station Model 1 runner or RQ2 experiment. The existing Model 0 contract and tests remain in place; generated inputs alone do not constitute a verified Model 1 baseline.

## Deferred behaviour and evaluation

Model 2 may explore B1 (patient-specific independent acceptance) or B2 (choice based on perceived queue/travel/preferences). Neither probability nor choice equation is validated. Li et al. [P10](RESEARCH.md#literature-register) observes **post-entry** switching; it does not establish an independent pre-entry refusal rule. True queue switching after entry would need a separate cancellation/ownership model. Define what each agent can observe; no agent can see future realized service durations.

For RQ2, preserve the same prerecorded arrivals, packages, attributes and per-visit service needs across candidate policies. Waiting, cycle time, utilization, completed patients/examinations, clearance time and fairness are **candidate** outcomes. Their definitions, time windows, replications, uncertainty measures and final policy set remain to be agreed before experiments. [VERIFICATION.md](VERIFICATION.md) separates Model 0 verification from the still-open Model 1 baseline and external validation.

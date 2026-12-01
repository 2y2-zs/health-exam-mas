# Simulation model specification

Time is measured in **minutes** unless stated otherwise. See [RESEARCH.md](RESEARCH.md) for the P01–P18 literature and [VERIFICATION.md](VERIFICATION.md) for checks and recorded results.

## Model Rule Register

Evidence labels distinguish **published case values**, **literature mechanisms**, **project adaptations** of published material, **project design choices**, **uncalibrated scenario assumptions**, and **synthetic verification fixtures**. A literature mechanism supports the idea named in the row. Any project-specific rule or value is identified separately.

**Status** refers to software. **Verified (M0)** refers to checks of the coordinated implementation under the synthetic fixture. Model 0 Gate 1 passed as reported by the student. **Implemented** identifies the working component or configuration. **Pending** identifies Model 1 integration still to be implemented. See the [verification record](VERIFICATION.md#status-and-provenance) for the source and scope of each result. Model 1 V1.0 is a literature-informed scenario with no daily-centre calibration.

| Rule ID | Category | Rule | Rationale | Evidence | Status |
| --- | --- | --- | --- | --- | --- |
| SH-01 | Architecture | Patient, Station, Routing/Flow and Coordinator have the responsibilities defined [below](#agents-and-decision-boundaries). SimPy advances time. | Keep patient state, station ownership and event coordination explicit. | **Literature mechanism:** Munavalli et al. (2020), P05, *Types of agents*, Algorithms 1–3. **Project design choice:** the Python/SimPy interfaces and ownership boundaries. | M0 implemented. M1 six-station integration pending. |
| SH-02 | Eligibility | Choose only from unfinished required exams whose hard predecessors are complete. Check a fixed route against the package before the run and each recommendation before travel. See [route eligibility](#route-eligibility). | A patient can have multiple legal next steps, even when the baseline follows one fixed route. | **Literature mechanism:** Chen et al. (2024), P14, §§2.2–2.3 and §5.1, separates service priority from routing. **Project design choice:** fixed-route eligibility and separate hard predecessors. | Verified (M0 T04). M1 routes configured and integration pending. |
| SH-03 | Patient behaviour | B0 accepts every legal recommendation. Fixed routing reads the required/completed exams and hard predecessors. | Hold patient decisions and flow common across baseline runs. | **Project design choice.** No direct evidence for universal compliance. | Verified (M0 coordinated flow). M1 integration pending. |
| SH-04 | Queue discipline | FCFS by station queue-entry time, then patient rank, then patient ID for equal ranks. Existing waiters retain their positions. | Allocate service by time spent eligible to wait at that station and resolve ties reproducibly. | **Literature mechanism:** Chen et al. (2021), P13, *Simulation assumptions*, item 2, models FIFO. Lin et al. (2017), P04, §2.3 (D3) and §§3.3–3.4, treats FCFS as station service selection. **Project design choice:** the tie-breaks and commit order. | Verified (M0 T02, T06, T10). M1 dispatch integration pending. |
| SH-05 | Service and capacity | One unbounded waiting list per station, homogeneous parallel servers, immediate dispatch when capacity and a waiter are available, and non-preemptive service over `[start, end)`. The baseline omits breaks, failures, cleaning, shared staff and overtime restrictions. | Preserve capacity accounting and allow a resource freed at `t` to start service at `t`. | **Project design choice.** No direct evidence for these combined availability and staffing assumptions. | Verified (M0 T03, T08) for capacity and release-to-start behaviour. M1 station integration pending. |
| SH-06 | Travel and waiting | Routing/decision takes zero simulated time. Travel reserves no queue place or server. Enter the queue on travel completion and measure station wait as `SERVICE_START − QUEUE_ENTRY ≥ 0`. | Measure waiting separately from movement. | **Project design choice.** No direct evidence for this queue-entry trigger at the intended centre. | Verified (M0 T01, T05). M1 travel integration pending. |
| SH-07 | Visit ownership | Maintain the [lifecycle and ownership contract](#patient-lifecycle-and-accounting), including a unique visit identity and one entry, start, completion and release per successful visit. | Prevent duplicate work, overlapping visits and stale releases. | **Project design choice.** No direct literature basis for the token or guard implementation. | Verified (M0 I2, I3, I8 and station guard checks). M1 integration pending. |
| SH-08 | Admission and drain | Admit once through cutoff `H` inclusive, reject later attempts, and continue until all admitted patients finish and queues/resources drain. Detect stalled work. | Keep intake and completed workload accounting consistent at closure. | **Project design choice.** The Model 1 cutoff value has its own basis in M1-08. | Verified (M0 T09) for cutoff and drain. M1 cutoff configured and drain integration pending. |
| SH-09 | Preflight and trace | Apply the [preflight and trace contract](#preflight-and-trace-contract). Log in append order and compare normalized traces without sorting. | Detect invalid inputs before admission and expose causal or ordering errors even if departure times agree. | **Project design choice:** the guards and log schema. **Literature mechanism:** Monks et al. (2019), P16, Tables 3–4 and §§5.4–5.6, supports reproducible reporting. | M0 arrival/package guards implemented and trace order verified (T06, T10). M1 run-level checks pending. |
| M0-01 | Stations and timing | Use the [A/B/C fixture](#model-0-synthetic-verification-fixture) with fixed station capacity, service time and travel time. Set arrivals and cutoff per test. | Allow independent calculation of event times, parallel service and waiting. | **Synthetic verification fixture.** Values are project-defined. | Verified (M0 T01–T10). |
| M0-02 | Packages and routing | Use the [Model 0 packages](#model-0-synthetic-verification-fixture), including P3 with A-before-C as its sole predecessor constraint. | Exercise package heterogeneity and distinguish a legal alternative route from an illegal recommendation. | **Synthetic verification fixture.** Package sets and precedence are project-defined. | Verified (M0 T04, T07). |
| M0-03 | Concurrent events | Run the packaged A/B/C `MultiStationCoordinator.run()` using the [six domain phases](#same-time-domain-order). | Commit state and free capacity before same-time decisions and keep FCFS tie order independent of native callbacks. | **Project design choice.** No direct literature basis for the six phases or A/B/C commit order. | Verified (coordinated M0 T06, T10 and mixed-B). Native comparison retains its documented failures. M1 reuse pending. |
| M1-01 | Stations and capacity | Use the six stations and capacities in the [Model 1 station table](#model-1-v10-selected-experimental-scenario). | Represent different examination types and parallel service. | **Published case values:** Lv et al. (2026), P11, Table 12 lists stations and room/device counts from batch examinations. **Project adaptation:** select six stations and treat those counts as simultaneous capacity. Daily staffing is unconfirmed. | Implemented in configuration. Coordinator integration pending. |
| M1-02 | Mean service demand | Use the [station means](#model-1-v10-selected-experimental-scenario). US uses sex-specific means. | Represent differences in mean workload across exams and US input groups. | **Published case values:** Lv et al. (2026), P11, §6.2 and Table 12, based on small samples (5–6 examinees per item). **Project adaptation:** transfer case means to the daily scenario. | Implemented in configuration and service input generation. No daily-centre calibration. |
| M1-03 | Package and sex mix | P1 = BD, ECG, IM, OPH (40%). P2 = P1 + XR (35%). P3 = P2 + US (25%). Male/female mix is 50:50 and informs the US mean. | Vary demand by package and supply the attribute used by the US service profile. | **Literature mechanism:** Ho et al. (2021), P06, Tables 2, 11 and 13, illustrates package/resource heterogeneity. **Uncalibrated scenario assumptions:** these exact exam sets, shares and sex mix have no direct source. | Implemented in configuration and arrival records. |
| M1-04 | Arrival process | Use homogeneous Poisson arrivals, default 35 patients/hour, with 20 and 45/hour as demand scenarios. | Provide a reproducible starting point and vary demand pressure. | **Uncalibrated scenario assumption.** No direct daily-centre evidence for the process or rates. | Implemented in input generation. |
| M1-05 | Service variability | Draw Gamma service durations with the M1-02 means and CV = 0.2. | Model positive durations with controlled variability around the case means. | **Uncalibrated scenario assumption.** Lv et al. (2026), P11, §6.2 and Table 12 supply means only for this use. Gamma and CV are project choices. | Implemented in per-visit input generation. Consumption during service pending. |
| M1-06 | Travel times | Entry to the first station takes 0 minutes and each inter-station move takes 1 minute. | Retain a travel interval with a simple and consistent baseline. | **Uncalibrated scenario assumption.** No direct source for these times. Lv et al. (2026), P11, Table 11 is a separate batch-case matrix. | Implemented in configuration. Travel integration pending. |
| M1-07 | Routing and rank | Follow BD→ECG→IM→OPH→XR→US, skipping exams outside the package. Declare no hard predecessors. Use registration order for patient rank and apply SH-03 and SH-04. | Hold flow and patient behaviour fixed while establishing the FCFS baseline. | **Project design choice.** No direct source for this sequence, absence of modelled clinical predecessors, or registration rank. | Routes and empty predecessor sets configured. Registration rank implemented in inputs. Flow and dispatch integration pending. |
| M1-08 | Run boundary | Admit through minute 480 inclusive under SH-08. | Bound the offered daily demand while counting all work generated by admitted patients. | **Uncalibrated scenario assumption.** No direct evidence for the 480-minute operating window. | Implemented in configuration and input horizon. Drain pending. |
| M1-09 | Reproducibility | Generate reusable `DayInputs` with separate seeded arrival, package, sex and service streams, and one service draw per `(patient_id, station_id)`. Keep realized future draws out of policy observations. | Reuse the same exogenous inputs across policies even when service order changes. | **Literature mechanism:** Munavalli et al. (2020), P05, *Simulation runs*, uses matched inputs. **Project design choice:** stream separation, visit keys and access boundary. | Implemented in input generation. Use by a complete runner and policy integration pending. |

## Agents and decision boundaries

- **Patient Agent** owns required and completed examinations, package and attributes, lifecycle state, location and at most one active visit.
- **Station Agent** owns the waiting list, parallel capacity, visit/token identity, service start/completion and release. It alone controls queue membership and service selection. In the coordinated path, request SimPy Resource capacity only after selecting a waiting visit and confirming capacity is available. This prevents a second queue from changing the order.
- **Routing/Flow mechanism** selects the patient's next eligible station. **Queue Scheduling** selects which waiting visit the station serves next.
- **Coordinator** commits domain actions in the specified phases independently of native callback insertion order. Domain patient state and SimPy process state are distinct.

A future queue policy can select a visit from the Station Agent's waiting list. Specify decision time, permitted observations, tie rule, non-preemption and Resource interaction before adopting a policy. Specify queue and service information visible to patients separately. Policy selection and RQ2 experiment details remain open. See [RQ2 candidates](RESEARCH.md#rq2-candidates-and-open-evidence).

## Model 0: synthetic verification fixture

| Station | Parallel capacity | Deterministic service time |
| --- | ---: | ---: |
| A | 1 | 4 |
| B | 1 | 3 |
| C | 2 | 5 |

Directed travel: A↔B = 1, B↔C = 1, A↔C = 2. Same-station travel and entry to the first station take 0 minutes.

| Package | Required examinations (set) | Default fixed route | Hard predecessors |
| --- | --- | --- | --- |
| P1 | {A, B} | A→B | None |
| P2 | {B, C} | B→C | None |
| P3 | {A, B, C} | A→B→C | A before C only |

### Route eligibility

`Remaining = Required − Completed` and `Eligible = {j ∈ Remaining : Pred(j) ⊆ Completed}`. A fixed route must be a permutation of the required set and obey its hard predecessors. For P3, A and B are initially eligible. After A, B and C are eligible, so A→C→B is legal. Reject illegal recommendations before travel or queue entry. Raise a configuration/state error when work remains and no station is eligible.

### Patient lifecycle and accounting

`ARRIVED → NEEDS_ROUTING → DECIDING → TRAVELLING → WAITING → IN_SERVICE → (NEEDS_ROUTING or FINISHED)`.

A successful visit is identified by `(patient_id, station_id, visit_id)`. A patient can hold at most one active visit or resource token and complete each required exam at most once. Reject repeated queue entry, completion or release. Commit completion, state update and release before a continuing patient requests another route. FINISHED requires all required tests completed with no outstanding request or token. Departure follows final release.

### Same-time domain order

| Phase | Action at simulated time `t` |
| ---: | --- |
| 0 | Record all due service completions. |
| 1 | Release those resources, commit completed tests, clear visits and update states. |
| 2 | Process admission attempts using the inclusive cutoff. |
| 3 | Commit due positive-duration travel first, then route new arrivals and complete zero-time entry travel. Next record departures and plan onward travel for patients released in phase 1. Use stable patient rank within each group. |
| 4 | Collect all patients ready to queue and commit their entries in station order A, B, C using the FCFS keys in SH-04. |
| 5 | Dispatch available capacity FCFS and record service starts. |

The coordinated entry is the formal Model 0 path. The Native patient-process/Resource path is a historical comparison prototype. Its two same-time failures are recorded in [VERIFICATION.md](VERIFICATION.md).

### Preflight and trace contract

Before processing, require unique station and patient IDs, valid positive capacities and service durations, finite nonnegative travel and arrival times, packages scoped to configured stations, complete routes with no duplicate stops, acyclic in-scope hard predecessors and compatible fixed routes. Reject a registration in the past without consuming its patient ID. A valid registration after cutoff remains an admission attempt. Check recommendations again at runtime.

Record `sim_time`, domain `phase` or equivalent order marker, `sequence_id`, `patient_id`, `station_id`, `visit_id`, `event_type`, previous/new state, recommended/chosen station, resource token/server ID where applicable, and `run_id`. Exclude only `run_id` and nondomain metadata from reproducibility comparisons. Check [I1–I9](VERIFICATION.md#model-0-invariants) at domain commit boundaries.

## Model 1 V1.0: selected experimental scenario

| Station | Capacity | Mean service time (min) |
| --- | ---: | ---: |
| US (ultrasound) | 4 | Male 7.32, female 11.37 |
| ECG (electrocardiography) | 2 | 3.00 |
| BD (blood draw) | 3 | 0.80 |
| IM (internal medicine) | 1 | 1.25 |
| XR (X-ray) | 1 | 1.00 |
| OPH (ophthalmology) | 1 | 1.30 |

For demand planning, approximate station offered load as `ρ_j = λ × Pr(package uses j) × mean_service_j / capacity_j` with consistent time units. For ECG, every package includes the exam, giving 0.875 at 35 patients/hour and 1.125 at 45 patients/hour. These are analytical screening values. On `model1/v1.0`, `model1_config.py` and `model1_inputs.py` supply the scenario configuration and stochastic inputs. Verification of the full six-station baseline follows runner integration.

## Deferred behaviour and evaluation

Model 2 may explore B1 (patient-specific independent acceptance) or B2 (choice based on perceived queues, travel and preferences). Both remain uncalibrated proposals. Li et al. (2025, online 2024), P10, §4.1, studies post-entry switching. A switching extension would require a separate queue cancellation and ownership model.

For RQ2, compare against FCFS using the matched inputs defined in M1-09. Keep routing, patient inputs and resources common across policies. Waiting, cycle time, utilization, completed patients/examinations, clearance time and fairness remain candidate outcomes. Agree outcome definitions, time windows, replications, uncertainty measures and comparison policies before experiments.

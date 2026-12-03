# Simulation model specification

Time is measured in **minutes** unless stated otherwise. See [RESEARCH.md](RESEARCH.md) for the P01–P19 literature and [VERIFICATION.md](VERIFICATION.md) for checks and recorded results.

## Model Rule Register

Evidence labels distinguish **published case values**, **literature mechanisms**, **project adaptations** of published material, **project design choices**, **uncalibrated scenario assumptions**, and **synthetic verification fixtures**. A literature mechanism supports the idea named in the row. Any project-specific rule or value is identified separately.

**Status** refers to software. **Verified (M0)** refers to checks of the coordinated implementation under the synthetic fixture. Model 0 Gate 1 passed as reported by the student. **Implemented** identifies the working component or configuration. **Pending** identifies Model 1 integration still to be implemented. See the [verification record](VERIFICATION.md#status-and-provenance) for the source and scope of each result. Model 1 V1.0 is a literature-informed scenario with no daily-centre calibration.

| Rule ID | Category | Rule | Rationale | Evidence | Status |
| --- | --- | --- | --- | --- | --- |
| SH-01 | Architecture | Patient, Station, Routing/Flow and Coordinator have the responsibilities defined [below](#agents-and-decision-boundaries). SimPy advances time. | Keep patient state, station ownership and event coordination explicit. | **Literature mechanism:** Munavalli et al. (2020), P05, *Types of agents*, Algorithms 1–3. **Project design choice:** the Python/SimPy interfaces and ownership boundaries. | M0 and M1 coordinated paths implemented. |
| SH-02 | Eligibility | Choose only from unfinished required exams whose hard predecessors are complete. Check a fixed route against the package before the run and each recommendation before travel. See [route eligibility](#route-eligibility). | A patient can have multiple legal next steps, even when the baseline follows one fixed route. | **Literature mechanism:** Chen et al. (2024), P14, §§2.2–2.3 and §5.1, separates service priority from routing. **Project design choice:** fixed-route eligibility and separate hard predecessors. | Verified (M0 T04). M1 reuses the route checks. |
| SH-03 | Patient behaviour | B0 accepts every legal recommendation. Fixed routing reads the required/completed exams and hard predecessors. | Hold patient decisions and flow common across baseline runs. | **Project design choice.** No direct evidence for universal compliance. | Implemented in both coordinated paths. |
| SH-04 | Queue discipline | FCFS by station queue-entry time, then patient rank, then patient ID for equal ranks. Existing waiters retain their positions. | Allocate service by time spent eligible to wait at that station and resolve ties reproducibly. | **Literature mechanism:** Chen et al. (2021), P13, *Simulation assumptions*, item 2, models FIFO. Lin et al. (2017), P04, §2.3 (D3) and §§3.3–3.4, treats FCFS as station service selection. **Project design choice:** the tie-breaks and commit order. | Verified (M0 T02, T06, T10). M1 uses the same dispatch keys. |
| SH-05 | Service and capacity | One unbounded waiting list per station, homogeneous parallel servers, immediate dispatch when capacity and a waiter are available, and non-preemptive service over `[start, end)`. The baseline omits breaks, failures, cleaning, shared staff and overtime restrictions. | Preserve capacity accounting and allow a resource freed at `t` to start service at `t`. | **Project design choice.** No direct evidence for these combined availability and staffing assumptions. | Verified (M0 T03, T08). M1 uses the configured capacities. |
| SH-06 | Travel and waiting | Routing/decision takes zero simulated time. Travel reserves no queue place or server. Enter the queue on travel completion and measure station wait as `SERVICE_START − QUEUE_ENTRY ≥ 0`. | Measure waiting separately from movement. | **Project design choice.** No direct evidence for this queue-entry trigger at the intended centre. | Verified (M0 T01, T05). M1 uses its configured travel times. |
| SH-07 | Visit ownership | Maintain the [lifecycle and ownership contract](#patient-lifecycle-and-accounting), including a unique visit identity and one entry, start, completion and release per successful visit. | Prevent duplicate work, overlapping visits and stale releases. | **Project design choice.** No direct literature basis for the token or guard implementation. | Verified (M0 I2, I3, I8 and station guards). M1 uses the same visit lifecycle. |
| SH-08 | Admission and drain | Admit once through cutoff `H` inclusive, reject later attempts, and continue until all admitted patients finish and queues/resources drain. Detect stalled work. | Keep intake and completed workload accounting consistent at closure. | **Project design choice.** The Model 1 cutoff value has its own basis in M1-08. | Verified (M0 T09 and deterministic M1 FCFS check). |
| SH-09 | Preflight and trace | Apply the [preflight and trace contract](#preflight-and-trace-contract). Log in append order and compare normalized traces without sorting. | Detect invalid inputs before admission and expose causal or ordering errors even if departure times agree. | **Project design choice:** the guards and log schema. **Literature mechanism:** Monks et al. (2019), P16, Tables 3–4 and §§5.4–5.6, supports reproducible reporting. | M0 preflight and trace checks recorded. M1 validates admitted service inputs and replays in append order. |
| M0-01 | Stations and timing | Use the [A/B/C fixture](#model-0-synthetic-verification-fixture) with fixed station capacity, service time and travel time. Set arrivals and cutoff per test. | Allow independent calculation of event times, parallel service and waiting. | **Synthetic verification fixture.** Values are project-defined. | Verified (M0 T01–T10). |
| M0-02 | Packages and routing | Use the [Model 0 packages](#model-0-synthetic-verification-fixture), including P3 with A-before-C as its sole predecessor constraint. | Exercise package heterogeneity and distinguish a legal alternative route from an illegal recommendation. | **Synthetic verification fixture.** Package sets and precedence are project-defined. | Verified (M0 T04, T07). |
| M0-03 | Concurrent events | Run the packaged A/B/C `MultiStationCoordinator.run()` using the [six domain phases](#same-time-domain-order). | Commit state and free capacity before same-time decisions and keep FCFS tie order independent of native callbacks. | **Project design choice.** No direct literature basis for the six phases or A/B/C commit order. | Verified (coordinated M0 T06, T10 and mixed-B). Native comparison retains its documented failures. M1 reuses the phases. |
| M1-01 | Stations and capacity | Use the six stations and capacities in the [Model 1 station table](#model-1-v10-selected-experimental-scenario). | Represent different examination types and parallel service. | **Published case values:** Lv et al. (2026), P11, Table 12 lists stations and room/device counts from batch examinations. **Project adaptation:** select six stations and treat those counts as simultaneous capacity. Daily staffing is unconfirmed. | Capacity configuration used by the six-station runner. |
| M1-02 | Mean service demand | Use the [station means](#model-1-v10-selected-experimental-scenario). US uses sex-specific means. | Represent differences in mean workload across exams and US input groups. | **Published case values:** Lv et al. (2026), P11, §6.2 and Table 12, based on small samples (5–6 examinees per item). **Project adaptation:** transfer case means to the daily scenario. | Implemented in configuration and service input generation. No daily-centre calibration. |
| M1-03 | Package and sex mix | P1 = BD, ECG, IM, OPH (40%). P2 = P1 + XR (35%). P3 = P2 + US (25%). Male/female mix is 50:50 and informs the US mean. | Vary demand by package and supply the attribute used by the US service profile. | **Literature mechanism:** Ho et al. (2021), P06, Tables 2, 11 and 13, illustrates package/resource heterogeneity. **Uncalibrated scenario assumptions:** these exact exam sets, shares and sex mix have no direct source. | Implemented in configuration and arrival records. |
| M1-04 | Arrival process | Use homogeneous Poisson arrivals, default 35 patients/hour, with 20 and 45/hour as demand scenarios. | Provide a reproducible starting point and vary demand pressure. | **Uncalibrated scenario assumption.** No direct daily-centre evidence for the process or rates. | Implemented in input generation. |
| M1-05 | Service variability | Draw Gamma service durations with the M1-02 means and CV = 0.2. | Model positive durations with controlled variability around the case means. | **Uncalibrated scenario assumption.** Lv et al. (2026), P11, §6.2 and Table 12 supply means only for this use. Gamma and CV are project choices. | Durations generated per visit and consumed at service start. |
| M1-06 | Travel times | Entry to the first station takes 0 minutes and each inter-station move takes 1 minute. | Retain a travel interval with a simple and consistent baseline. | **Uncalibrated scenario assumption.** No direct source for these times. Lv et al. (2026), P11, Table 11 is a separate batch-case matrix. | Configured travel times used by the runner. |
| M1-07 | Routing and rank | Follow BD→ECG→IM→OPH→XR→US, skipping exams outside the package. Declare no hard predecessors. Use registration order for patient rank and apply SH-03 and SH-04. | Hold flow and patient behaviour fixed while establishing the FCFS baseline. | **Project design choice.** No direct source for this sequence, absence of modelled clinical predecessors, or registration rank. | Configured routes and registration ranks used by the runner. |
| M1-08 | Run boundary | Admit through minute 480 inclusive under SH-08. | Bound the offered daily demand while counting all work generated by admitted patients. | **Uncalibrated scenario assumption.** No direct evidence for the 480-minute operating window. | Inclusive cutoff and drain checked with a deterministic day. |
| M1-09 | Reproducibility | Generate reusable `DayInputs` with separate seeded arrival, package, sex and service streams, and one service draw per `(patient_id, station_id)`. Keep realized future draws out of policy observations. | Reuse the same exogenous inputs across policies even when service order changes. | **Literature mechanism:** Munavalli et al. (2020), P05, *Simulation runs*, uses matched inputs. **Project design choice:** stream separation, visit keys and access boundary. | Implemented for FCFS. Seeded day replay checked. Policy comparison pending. |
| V11-01 | Stations and resources | Retain the six capacities and service means in the V1.0 station table. One Effective Service Unit (ESU) serves one patient at a time. | A room, device and necessary staff must be available together for an exam. Concurrent ESUs limit starts. | P11 §6.2, Table 12: **case counts and means**. Treating a count as continuously staffed, interchangeable ESUs is a **project adaptation**. | Implemented. All six capacities and both sets of conditional means checked at the Stage 5 gate. |
| V11-02 | Patient attributes | Store ID, registration rank/time, package and required set, and the sex category used for US service. Track route, location, lifecycle, completed exams and timestamps. | Rank resolves ties, package drives workload and subgroup analysis, and sex selects the published US mean. State supports eligibility and waiting measurement. | **Mechanisms:** P05 agent descriptions/Algorithms 1–3; P06 Tables 2, 11 and 13; P11 §6.2/Table 12; P13 simulation assumptions; P14 §§2.2–2.3. **Assumptions:** independent marks and 50:50 M/F mix carried from V1.0. | Implemented in Stage 1. |
| V11-03 | Exam packages | All patients need BD, ECG, IM and OPH. Add neither optional exam (30%), XR only (45%), US only (10%) or both (15%). | Separate XR and US inclusion while preserving the baseline marginal workloads. | P06 package–resource relationships and P11 §6.2 motivate heterogeneity. Exact combinations and shares are **project assumptions**. | Implemented in Stage 1. |
| V11-04 | Routes and eligibility | Select R0, R1 (primary) or R2 as defined below. Use a configurable acyclic predecessor graph, empty by default. | Separate the next exam decision from service selection within a station. | P14 §§2.2–2.3 distinguishes routing and priority; P11 §5 models case-specific constraints. The ordering modes and BD-first convention are **project workflow choices**. | Implemented in Stage 1. |
| V11-05 | Arrival intensity | A0 and A1 are core profiles; A2 is a sensitivity profile. Normalise all at 20, 35 or 45 patients/hour averaged over eight hours. | Vary temporal concentration at equal expected daily volume. | **Assumptions:** Poisson process family, demand levels, A1 profile. P19 Table 2 supplies **case counts** for A2; normalisation and zero tail are **project adaptations**. | Implemented and input-tested in Stage 2. |
| V11-06 | Service variability | Given station and applicable sex-specific mean, use independent Gamma service needs per visit; allow a positive CV per station, initially 0.2 throughout. | Separate mean demand from service-time variability. | P11 §6.2/Table 12 supplies **case means**. Gamma family, CVs, conditional independence and transfer to daily practice are **uncalibrated assumptions**. | Implemented and input-tested in Stage 2. |
| V11-07 | Movement | Apply the directed six-station submatrix below, in minutes, after release; movement consumes no ESU or queue place. | Retain path-dependent time differences when routes vary. | P11 p. 12, Table 11: **published case transitions**. Restriction to six stations and deterministic use in a daily centre are **project adaptations**. | Stage 3 implemented. All 36 entries and actual directed legs checked. |
| V11-08 | Boundary and behaviour | Arrival is registration completion. Accept through H = 480 inclusive, use zero entry travel, then drain. B0 accepts each eligible recommendation. | Fix the observed start of cycle time and count all work induced by the admitted cohort. | **Project choices:** SH-03, SH-06 and SH-08; P05 agent mechanism and P16 STRESS reporting do not supply a daily operating window or a compliance rate. | Verified through the shared runner, including Stage 3 travel across cutoff and complete drain. |
| V11-09 | Station queue | Use the shared non-preemptive FCFS rule SH-04/05, including tie-breaks and immediate dispatch. | Keep queue discipline constant across route, demand and resource scenarios. | P13 simulation assumptions, FIFO; P04 §2.3 D3, station selection. Tie-breaks and six-phase ordering are **project choices**. | Exercised by Stage 1 through the shared runner. |
| V11-10 | Matched inputs | Extend DayInputs with versioned patient marks, routes, directed travel legs and service needs; match admission counts and rank-specific marks across arrival profiles. | Isolate timing effects and allow reproducible replay without exposing future service draws to the scheduler. | P05 *Simulation runs* motivates **matched-input experiments**. Coupling and stream keys below are **project design choices**. | Stages 1–3 implemented. Stage 3 records the matrix and patient paths; replay checks the effective centre configuration. |
| V11-11 | Outcomes | Use daily mean total waiting as primary; report the patient, station and system measures below. | Describe tails, subgroup differences and operating burden alongside the mean. | P14 §§2.2–2.3 and §5.1 distinguish station and patient waiting; P16 Tables 3–4 support transparent reporting. Windows and estimands are **project choices**. | Implemented in Stage 4. Deterministic outcomes, full-day conservation and daily inference checked. |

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

For demand planning, approximate station offered load as `ρ_j = λ × Pr(package uses j) × mean_service_j / capacity_j` with consistent time units. For ECG, every package includes the exam, giving 0.875 at 35 patients/hour and 1.125 at 45 patients/hour. These are analytical screening values. `run_model1_fcfs(config, day_inputs)` reuses the six domain phases. The Coordinator visits stations in ascending ID order for service completion, release, queue entry and dispatch. Within each station, dispatch uses the FCFS keys in SH-04.

## Model 1 V1.1 proposed FCFS baseline

Stages 1–3 implement patient routes, stochastic inputs and directed travel on the shared FCFS runner. The rules above labelled V11 apply only to this version. SH rules apply where compatible. M1-01 through M1-09, the V1.0 runner and its 90 recorded days remain the historical baseline. E1–E4 and their evidence requirements are defined in [VERIFICATION.md](VERIFICATION.md#model-1-v11-verification-and-experiment-plan).

Stage 1 entry point (Python):

```python
from health_exam_mas.model1_config import default_model1_config
from health_exam_mas.model1_fcfs import run_model1_fcfs
from health_exam_mas.model1_v11 import PatientRouteRules, generate_v11_day_inputs

centre = default_model1_config()
day = generate_v11_day_inputs(centre, seed=7, rules=PatientRouteRules(mode="R1"))
log = run_model1_fcfs(centre, day)
```

The centre supplies the existing HPP, six resources, service parameters and 0/1-minute travel. For this entry point, `PatientRouteRules` supplies the package marginals, predecessors and route mode. Independent uniforms keyed by seed, patient ID and mark determine XR, US and sex. A separate per-patient stream chooses among eligible exams in sorted station-ID order. The input generator samples Gamma service needs from a separate stream for each patient/station pair. During simulation the station reads this duration after selecting the FCFS visit. Registration time and sex accompany the inherited live patient state. The patient's package supplies required exams and the ordered route, and event records supply transition timestamps. `V11DayInputs.to_json()` and `from_json()` preserve realised inputs for replay with the same centre configuration.

### Patients, resources and routing

The V1.0 station table specifies the V1.1 nominal capacities and conditional means. Each ESU owns an examination for its full sampled duration. All ESUs at a station draw from one unbounded queue. Shared staff, breaks, downtime and within-station server differences are outside the primary scenario. Registration service, pre-registration waiting and exit travel are outside the model clock. Age, mobility, preferences and other demographic fields require evidence linking them to a mechanism or a specified analysis before inclusion.

The four package labels for reporting are **core**, **core + XR**, **core + US** and **core + XR + US**. Baseline marginals are XR = 45% + 15% = 60% and US = 10% + 15% = 25%. Independent XR and US inclusion reproduces these four shares; this is a scenario assumption about their joint distribution. Package membership defines a set of exams, each visited exactly once.

- **R0:** filter BD → ECG → IM → OPH → XR → US to the required set. Reject a configured route that violates a hard predecessor.
- **R1 (primary):** place BD first. For each remaining position draw uniformly from the currently eligible unfinished exams using the patient's route stream. Reject a configuration in which BD has a required predecessor. BD-first is a workflow convention for R1.
- **R2:** use the same sequential eligible-set draw from the first position, including BD among the candidates. With an empty graph this yields a uniform permutation. With constraints this defines a sequential selection distribution.
- Validate graph endpoints and acyclicity within each package before running. Reject a configuration with an unresolved predecessor or no legal continuation. B0 follows the precomputed legal route. Route construction has no access to future workload, queue lengths or sampled service durations.

For station mean service time `m` and coefficient of variation `v_j`, use Gamma shape `1/v_j²` and scale `m v_j²` minutes. Only US uses different means by sex. Transfer the following direct travel times without symmetrisation or shortest-path substitution. Rows are origins and columns are destinations.

| From / To (min) | BD | ECG | IM | OPH | XR | US |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BD | 0 | 0.47 | 0.34 | 0.48 | 0.09 | 0.50 |
| ECG | 0.44 | 0 | 0.13 | 0.05 | 0.22 | 0.20 |
| IM | 0.31 | 0.13 | 0 | 0.14 | 0.22 | 0.16 |
| OPH | 0.45 | 0.05 | 0.14 | 0 | 0.36 | 0.17 |
| XR | 0.09 | 0.25 | 0.25 | 0.39 | 0 | 0.40 |
| US | 0.47 | 0.20 | 0.16 | 0.17 | 0.37 | 0 |

### Arrival profiles and matched DayInputs

Use hourly bins starting at registration opening (model minute 0). The following vectors are rates in patients/hour at average demand 35. For demand `d`, multiply every component by `d/35`. Convert to patients/minute for the simulation clock. Hour boundaries use the next bin; the admission cutoff still accepts a supplied arrival exactly at H.

| Profile | Eight consecutive one-hour rates at d = 35 | Use |
| --- | --- | --- |
| A0 | 35, 35, 35, 35, 35, 35, 35, 35 | Core HPP |
| A1 | 60, 55, 45, 35, 30, 25, 20, 10 | Core piecewise NHPP, assumed morning peak |
| A2 | (280/150) × (46, 66, 28, 10, 0, 0, 0, 0) | Concentrated NHPP stress case, P19 Table 2 proportions |

Each integral is `8d`, giving expected daily counts 160, 280 or 360. A2 maps P19's 07:00–11:00 bins to the first four model hours. Using exact counts avoids rounding the published percentages. The expectation fixes neither a daily quota nor the realised number in each bin.

For a replicate and demand level, draw one shared `N ~ Poisson(8d)` and sort N independent uniform quantiles in (0,1). Give patients stable IDs and ranks in this order. For each profile transform the same ordered quantiles using the inverse normalised cumulative intensity `F_A(t) = Λ_A(t)/Λ_A(H)`. Skip zero-mass bins. This constructs the appropriate Poisson process marginally and pairs exactly the same patients across A0/A1/A2. Across replicate IDs, use independent streams.

Persist the schema version, replicate key, demand, profile, input configuration/version, patient IDs/ranks, arrival quantiles/times, package and sex marks, required sets, ordered routes, per-leg travel and per-patient/station service needs. Use separate streams keyed by mechanism, patient and station or route decision where relevant. Materialise values before dispatch; iteration order, event order and scenario evaluation order must not affect them. For an arrival-profile pair only times and profile metadata change. For a route treatment share service needs and patient marks and recompute only the affected route and legs. For US uptake or CV treatments reuse latent uniforms for optional-exam membership or Gamma quantiles, retaining draws for common unaffected visits. Include the travel matrix version; deterministic travel needs no extra random draw. Keep V1.0 inputs separately identifiable and replayable with their original runner.

**Stage 2 generation and replay.** Use `generate_stage2_day_inputs` from `health_exam_mas.model1_stochastic`. Its defaults are A0 arrivals and the Stage 1 R1 route. The arrival count uses NumPy PCG64 and a Poisson variate. Independent position uniforms are keyed by demand and replicate and shared across profiles. The conditional inverse interpolates within positive-mass bins. A2 registrations finish before minute 240. Zero demand produces an empty day. The admission boundary remains minute 480.

Each visit has one open-interval uniform keyed by stage, replicate, patient ID and station. SciPy's inverse regularised incomplete gamma function, `gammaincinv`, supplies the unit-scale Gamma quantile. Multiplication by the station scale yields service minutes. The optional `station_cvs` mapping overrides individual stations; other stations use the centre's global CV (default 0.2). The station looks up the realised duration after FCFS selects the visit.

```python
from health_exam_mas.model1_stochastic import generate_stage2_day_inputs
from health_exam_mas.model1_v11 import V11DayInputs

day = generate_stage2_day_inputs(centre, seed=7, profile="A1")
restored = V11DayInputs.from_json(day.to_json())
log = run_model1_fcfs(restored.centre.as_config(), restored)
```

The Stage 2 JSON schema records the effective centre settings and version, demand, profile, replicate, arrival quantiles, patient marks, package labels and routes, visit quantiles and realised durations. A stored route lists the required exams in visit order. Regeneration with station overrides uses `dict(restored.centre.station_cvs)`. Stage 1 generation retains its original entry point and stream semantics. The reader dispatches by schema version. Stages 1 and 2 use their original constant travel times.

**Stage 3 travel and replay.** The shared runner uses T1 by default for Stage 3 inputs. P11 Table 11 reports small-sample measurements in one centralised examination case. Applying those times as deterministic direct transfers in this daily centre is an uncalibrated project adaptation. T0 assigns one minute to every distinct station pair. Entry takes zero minutes, and release of the last examination leads directly to departure. After each earlier release the Coordinator looks up the actual origin and eligible destination, completes travel in phase 3, then admits the patient to the destination queue in phase 4. A zero-duration transfer in a custom matrix also completes before that timestamp's queue entries and FCFS dispatch.

```python
from health_exam_mas.model1_spatial import T0, generate_stage3_day_inputs

day = generate_stage3_day_inputs(centre, seed=7)  # T1; pass travel=T0 for uniform travel
restored = V11DayInputs.from_json(day.to_json())
log = run_model1_fcfs(day_inputs=restored)
```

The Stage 3 schema adds the travel profile, version, complete matrix in minutes and an ordered list of (origin, destination, minutes) for each patient, starting at ENTRY. The reader reconciles these lists with the matrix and stored routes. A custom directed matrix uses `TravelMatrix("T1", version, rows)` with a distinct version for changed values. Travel adds no random draws. To compare T0 and T1 on an existing stochastic day, use `Stage3DayInputs.from_stage2(day, travel=T0)` or pass T1.

For Stages 2 and 3, the recorded centre supplies the replay configuration. Supplying a centre explicitly checks its effective settings against the snapshot before the first event. The day supplies patient rules, per-station CVs and, for Stage 3, the matrix. Stage 3 requires the historical scalar travel field to have its standard one-minute value so a conflicting scalar cannot be silently replaced. V1.0 and Stage 1 lack centre snapshots and still require their original external configuration.

### Outcomes and sampling windows

Let `a_i` be registration completion, `d_i` departure, `q_ij` station queue entry, `s_ij` service start and `e_ij` service end. Follow every admitted patient through drain. Use half-open service intervals and integrate piecewise-constant states from the ordered trace. Let `Q_j(t)` count eligible waiting patients only and `B_j(t)` count occupied ESUs. Use the completed timestamp bucket for time-persistent states; preserve the raw phase order for the audit.

| Level | Daily estimator and window |
| --- | --- |
| Patient | Visit wait = `s_ij − q_ij`; patient total wait `W_i` is its sum over visits. **Primary:** arithmetic mean of `W_i` among that day's admitted patients. Compute the daily linear-interpolated P95 of the same totals. Cycle = `d_i − a_i`; service = sum of `e_ij − s_ij`; travel = sum of actual travel-end minus travel-start. Report daily cohort means and check cycle = wait + service + travel per patient. |
| Package | For each of the four packages record daily n, mean and P95 total wait and mean cycle for its admitted cohort. Report counts alongside differences in waiting burden; package workload differs. Interpret these as descriptive subgroup measures. |
| Station | Over `[0,H)`, utilisation = `100 × ∫B_j(t)dt/(H c_j)`; mean queue length = `∫Q_j(t)dt/H`; maximum = largest post-bucket queue persisting in the window, including zero. Report mean and P95 visit wait for all required visits to j through drain. For hourly congestion, repeat the integrals and maximum on each 60-minute bin and summarise waits by queue-entry hour, following each visit to its start. Distinguish after-cutoff entries as a separate group. |
| System | Remaining at cutoff = admissions minus departures after processing all events at H. Clearance = `max(0, last departure − H)`. Define daily **makespan** as last departure minus first admitted arrival (minutes). After-cutoff work = `∫[H,drain) B_j(t)dt` per station and summed over stations, in busy ESU-minutes. Split straddling services at H. Clearance is elapsed time; workload sums concurrent resource use. |

Save each replicate's numerators, denominators and daily estimates. Average daily estimates with equal day weights within a scenario, including daily percentiles. Report sample SD and two-sided Student-t 95% intervals for the mean across independent days. For empty patient/visit groups mark the corresponding mean and P95 unavailable and report the number of contributing days. For an empty day define makespan, census, workload and clearance as zero. Use paired daily differences for matched scenario contrasts. All thresholds and sensitivity runs below concern software or scenario behaviour; clinical validity requires independent operating data.

**Stage 4 analysis interface.** Supply raw append-order records and the same day inputs used for replay. Each result table is a list of row dictionaries suitable for JSON or CSV. The keys are scenario ID, replicate key, configuration SHA-256 and input SHA-256. The configuration digest covers the stochastic and spatial rules, excluding the seed and realised day. For versioned days the input digest covers the exact input JSON. V1.0 rich output needs the original centre and an explicit replicate key. The historical `analyse_day(records, cfg, inputs)` still returns its two original CSV projections.

| Table | Row and estimand |
| --- | --- |
| `patients`, `visits` | One row per admitted patient or completed visit through drain. Registration is `arrival_min`. The patient row includes sex and ordered route; each visit retains entry, start, end and complete wait. |
| `system`, `packages` | One system row or one row per package per day. Preserve counts, sums, means and the daily linear P95. Package differences describe waiting burden under different examination requirements. |
| `stations` | One row per station. Busy ESU-minutes and queue patient-minutes are the numerators for operating utilisation and mean queue length. Available ESU-minutes and window minutes are the denominators. Full-day visits and wait statistics follow the admitted patients through drain. |
| `hourly_stations` | Eight half-open hours plus `after_cutoff` per station. An entry exactly at H belongs to that last group. Waiting is assigned by queue-entry time even when service starts in a later bin. The after-cutoff exposure extends from H to the last departure if later. Its zero-length window has undefined utilisation and mean queue length. |
| `intervals` | Positive-length half-open intervals with the completed bucket's patient census and each station's queue and busy counts. Include idle time from opening through the later of H and the last departure. Maxima use only states that persist for positive time. |

```python
from health_exam_mas.model1_analysis import analyse_performance
from health_exam_mas.model1_replications import summarise_replications, paired_comparison

tables = analyse_performance(log.records, day, scenario_id="A0-35-R1-T1")
system_row = tables["system"][0]
# reference_days and comparison_days contain one such row per replicate.
summary = summarise_replications(reference_days, "p95_total_wait_min")
contrast = paired_comparison(reference_days, comparison_days, "mean_total_wait_min")
```

Summarise one metric and stratum at a time, with equal weights for defined daily estimates. `n_days` is the number supplied and `n_contributing` is the denominator for the mean. SD and two-sided t intervals require two contributing days. Undefined values are `None` (JSON null). A half-width divided by the absolute mean is a fraction. For numerical zero, the default absolute threshold is `near_zero=1e-12` in the metric's units; callers may supply a substantive threshold before analysis. The operational precision target for formal experiments remains open. Pairing requires distinct scenarios, consistent metric and stratum, unique keys and identical key sets. The output retains comparison-minus-reference differences by key and their summary. A present pair with either estimate undefined contributes no difference. An entirely absent scenario cannot identify a sample; an empty patient day still supplies its labelled system row.

## Deferred behaviour and evaluation

Model 2 may explore B1 (patient-specific independent acceptance) or B2 (choice based on perceived queues, travel and preferences). Both remain uncalibrated proposals. Li et al. (2025, online 2024), P10, §4.1, studies post-entry switching. A switching extension would require a separate queue cancellation and ownership model.

For RQ2, compare against FCFS using the matched inputs defined in M1-09. Keep routing, patient inputs and resources common across policies. Waiting, cycle time, utilization, completed patients/examinations, clearance time and fairness remain candidate outcomes. Agree outcome definitions, time windows, replications, uncertainty measures and comparison policies before experiments.

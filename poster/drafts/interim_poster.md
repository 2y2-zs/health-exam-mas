# Multi-Agent Simulation and Comparative Evaluation of Queue Scheduling Policies for Daily Health Examination Centres

## Abstract

Two patients can arrive at a health examination centre in one order and reach their next shared station in the opposite order. This project models how station queues form as patients complete different examination packages. A six-station Python/SimPy simulation now runs a full day under first-come, first-served (FCFS). Ninety simulated days quantify how waiting and clearance vary with demand under FCFS.

## Introduction

At each examination, two decisions affect waiting. Routing determines which station a patient visits next. Queue scheduling determines which waiting patient gets a free server [1], [2]. At the baseline, a station serves patients in the order they join its own queue. A patient who registered later can therefore receive service first if they reached that station earlier.

## Motivation & Research Questions

- **RQ1.** How can a daily-centre simulation represent different examination needs and verify that patients complete their packages within station capacities?
- **RQ2.** With the same patients, routes and resources, how does the choice of station queue rule affect waiting and centre operations?
- **RQ3 (optional).** If the comparison identifies a reproducible limitation, can a focused change address it?

## Research Methodology

**Published inputs.** Lv et al. report examination times and room or device counts for a batch examination setting [3, Sec. 6.2, Table 12]. Model 1 adapts these counts as parallel capacities for blood draw (3), ECG (2), internal medicine (1), ophthalmology (1), X-ray (1) and ultrasound (4). The service means include sex-specific ultrasound times.

**Scenario assumptions.** Patients follow a fixed route through the exams in their package. The three packages have assumed shares of 40%, 35% and 25%. Arrivals follow a homogeneous Poisson process, with a baseline rate of 35 patients/hour. Service times follow Gamma distributions with a coefficient of variation of 0.2. Travel takes one minute between stations. These choices await calibration against daily-centre data.

**Implementation.** Patient agents track required and completed exams. Stations own their queues and servers. The coordinator orders events that share a timestamp. Munavalli et al. used matched inputs in outpatient simulations [4]. Here, separate random streams fix arrivals, packages, sex and service times so each policy can face the same day.

## Performance Verification

The student reports that all Model 0 independent acceptance scenarios passed on 30 November 2026. On 1 December, Model 1 development checks recorded six passing FCFS integration tests and 53 passing Coordinator and station regression cases.

Six additional FCFS runs covered 20, 35 and 45 arrivals/hour, each with seeds 7 and 19. Every admitted patient departed once. Every required visit completed and released its server. Occupancy stayed within capacity at each station and returned to zero. In the 45/hour run with seed 7, 47 patients remained after events at minute 480. The last patient left 82.02 minutes later. This trace checks that the runner continues serving patients after admissions close.

## Comparison & Evaluation

Across 30 days per rate, mean total patient waiting was 0.81, 5.62 and 39.05 minutes at 20, 35 and 45 arrivals/hour, respectively. ECG utilisation reached 98.30% at 45/hour, when the mean time to clear the centre after cutoff was 91.99 minutes. These results describe an uncalibrated FCFS scenario. RQ2 will compare a selected rule with FCFS on matched days, keeping routes, staffing and sampled service needs fixed. A rule may use only information available when a server becomes free. Station wait (service start minus queue entry) and time from admission cutoff to final departure are candidate measures. Policy selection, outcome definitions, replication counts and uncertainty estimates remain open.

## Conclusion & Plan for S2

The runner links patient routes, queue entry and server release in a replayable trace. The applicable Model 1 invariants held across all 90 baseline days. Next, select an RQ2 policy and compare it with FCFS on matched inputs, then assess sensitivity to demand assumptions. The Dissertation will report which findings depend on those assumptions. External validation requires operating data from a daily centre.

## References

[1] Lin, Ling, and Yeung, “Resource Allocation and Outpatient Appointment Scheduling Using Simulation Optimization,” 2017. [doi:10.1155/2017/9034737](https://doi.org/10.1155/2017/9034737).

[2] Chen et al., “Frontiers in Operations: Waiting Experience in Open-Shop Service Networks: Improvements via Flow Analytics and Automation,” 2024. [doi:10.1287/msom.2022.0590](https://doi.org/10.1287/msom.2022.0590).

[3] Lv et al., “Optimization of Batch Centralized Health Examination Scheduling Considering Inter-Item Transition Time and Sex Differences: An Empirical Optimization Study,” 2026. [doi:10.1002/hsr2.72912](https://doi.org/10.1002/hsr2.72912).

[4] Munavalli et al., “An intelligent real-time scheduler for out-patient clinics: A multi-agent system model,” 2020. [doi:10.1177/1460458220905380](https://doi.org/10.1177/1460458220905380).

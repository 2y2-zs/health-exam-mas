# Multi-Agent Simulation and Comparative Evaluation of Queue Scheduling Policies for Daily Health Examination Centres

## Abstract

This project develops a multi-agent discrete-event simulation of a six-station health examination centre using Python and SimPy. Model 1 V1.1 completed 450 exploratory first-come, first-served (FCFS) scenario-days. At the same expected volume of 280 patients per day, concentrating arrivals in the morning increased mean patient waiting by 32.23 minutes on matched days (95% CI 27.41–37.05). These results establish a reproducible baseline for studying dynamic centre operations and comparing station queue policies.

## Introduction

Routing determines which station a patient visits next. Queue scheduling determines which waiting patient gets a free server [1], [2]. In the FCFS baseline, stations serve patients in the order they join the local queue. A patient who registered later can receive service first by reaching that station earlier.

## Motivation & Research Questions

- **RQ1.** How can a daily-centre simulation represent different examination needs and verify that patients complete their packages within station capacities?
- **RQ2.** With the same patients, routes and resources, how does the choice of station queue rule affect waiting and centre operations?
- **RQ3 (optional).** If the comparison identifies a reproducible limitation, can a focused change address it?

## Research Methodology

**Published inputs.** Lv et al. report service means, room or device counts and directed transfer times for batch examinations [3, Tables 11–12]. V1.1 adapts the counts as parallel capacities for blood draw (3), ECG (2), internal medicine (1), ophthalmology (1), X-ray (1) and ultrasound (4). Only ultrasound uses sex-specific service means.

**Scenario assumptions.** All patients need the four core examinations. The assumed package shares are 30% core only, 45% core plus X-ray, 10% core plus ultrasound and 15% all six (Figure 1). In the primary routing mode (R1), blood draw is first and each subsequent station is drawn uniformly from the patient's eligible remaining examinations. The main comparison uses constant-rate (A0) and morning-peaked (A1) Poisson arrivals at 20, 35 and 45 patients/hour averaged over eight hours. Service durations are Gamma with a coefficient of variation of 0.2 in the main scenarios. Direct travel uses the published matrix (T1). Admit through minute 480, then finish every admitted patient's package.

**Implementation.** Patient agents track required and completed examinations. Station agents manage queues and servers. A coordinator orders events at shared timestamps. Versioned inputs and separate random streams preserve patient marks and service needs across matched scenarios [4].

## Performance Verification

The student reported independent Model 0 acceptance on 30 November 2026. The V1.1 E1/E2 development gate passed, including production-path checks against isolated M/M/1 and M/M/2 queues. All 450 Stage 6 scenario-days passed I1–I9 and full-centre conservation checks and drained completely. All 360 planned contrast-day pairs passed input-matching checks. The student confirmed independent V1.1 Stage 7 acceptance on 15 December 2026.

For the archived A1 day at 35 patients/hour (seed 61000), 290 of 293 admitted patients had departed by minute 480. The last patient left at minute 483.62 (Figure 2).

## Comparison & Evaluation

E3 covered six arrival scenarios (180 days), and E4 tested nine one-factor variations (270 days), with 30 independent replicate days per scenario. Within A1, mean total waiting rose from 3.13 to 39.32 to 103.45 minutes at 20, 35 and 45 patients/hour, respectively. At 45/hour, the mean daily P95 wait was 154.24 minutes, and mean clearance after cutoff was 66.46 minutes (Figure 4).

ECG had the highest mean utilisation in the three A1 scenarios, reaching 98.93% at 45/hour (Figure 5). In the paired E4 capacity scenario at 35/hour, adding a third ECG server reduced mean waiting by 18.84 minutes (95% CI 16.50–21.17). These are synthetic FCFS scenario effects. Calibration and validation against operating data are pending.

## Conclusion & Plan for S2

The V1.1 baseline shows how arrival timing and station capacity can affect waiting under FCFS. The S2 plan has two parallel research directions (Figure 3). **Dynamic multi-agent simulation** will investigate candidate representations of changing demand and resource availability and how agents respond to those changes. **Intelligent Scheduling** will investigate candidate queue policies that use observable station state and compare any approved policy with FCFS on matched days.

Both directions will consider waiting and tail risk, subgroup burden, station use and post-cutoff workload together. The mechanisms, policy choice and evaluation protocol remain candidates for review.

## References

[1] C. K. Y. Lin, T. W. C. Ling, and W. K. Yeung, “Resource allocation and outpatient appointment scheduling using simulation optimization,” *Journal of Healthcare Engineering*, vol. 2017, no. 1, 2017, Art. no. 9034737, doi: [10.1155/2017/9034737](https://doi.org/10.1155/2017/9034737).

[2] M. Chen, O. Baron, A. Mandelbaum, J. Wang, G. B. Yom-Tov, and N. Arber, “Frontiers in operations: Waiting experience in open-shop service networks: Improvements via flow analytics and automation,” *Manufacturing & Service Operations Management*, vol. 26, no. 4, pp. 1211–1228, 2024, doi: [10.1287/msom.2022.0590](https://doi.org/10.1287/msom.2022.0590).

[3] M. Lv, X. Zhao, F. Sun, Y. Kong, and X. Wang, “Optimization of batch centralized health examination scheduling considering inter-item transition time and sex differences: An empirical optimization study,” *Health Science Reports*, vol. 9, no. 8, 2026, Art. no. e72912, doi: [10.1002/hsr2.72912](https://doi.org/10.1002/hsr2.72912).

[4] J. R. Munavalli, S. V. Rao, A. Srinivasan, and G. G. van Merode, “An intelligent real-time scheduler for out-patient clinics: A multi-agent system model,” *Health Informatics Journal*, vol. 26, no. 4, pp. 2383–2406, 2020, doi: [10.1177/1460458220905380](https://doi.org/10.1177/1460458220905380).

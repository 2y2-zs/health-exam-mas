# Multi-Agent Simulation and Comparative Evaluation of Queue Scheduling Policies for Daily Health Examination Centres

## Abstract

This project develops a multi-agent discrete-event simulation of a six-station health examination centre using Python and SimPy. Across 90 simulated days under first-come, first-served (FCFS) scheduling, mean total patient waiting increased from 5.62 to 39.05 minutes as the arrival rate rose from 35 to 45 patients/hour. ECG utilisation reached 98.30% under high demand. These results establish a reproducible baseline for subsequent comparisons of queue scheduling policies.

## Introduction

At each examination, two decisions affect waiting. Routing determines which station a patient visits next. Queue scheduling determines which waiting patient gets a free server [1], [2]. At the baseline, a station serves patients in the order they join its own queue. A patient who registered later can therefore receive service first if they reached that station earlier.

## Motivation & Research Questions

- **RQ1.** How can a daily-centre simulation represent different examination needs and verify that patients complete their packages within station capacities?
- **RQ2.** With the same patients, routes and resources, how does the choice of station queue rule affect waiting and centre operations?
- **RQ3 (optional).** If the comparison identifies a reproducible limitation, can a focused change address it?

## Research Methodology

**Published inputs.** Lv et al. report examination times and room or device counts for a batch examination setting [3, Sec. 6.2, Table 12]. Model 1 adapts these counts as parallel capacities for blood draw (3), ECG (2), internal medicine (1), ophthalmology (1), X-ray (1) and ultrasound (4). The service means include sex-specific ultrasound times.

**Scenario assumptions.** Patients follow a fixed route through the exams in their package. The assumed shares are 40% for P1, 35% for P2 and 25% for P3 (Figure 1). Arrivals follow a homogeneous Poisson process, with a baseline rate of 35 patients/hour. Service times follow Gamma distributions with a coefficient of variation of 0.2. Travel takes one minute between stations. These choices await calibration against daily-centre data.

**Implementation.** The framework integrates Multi-Agent Systems (MAS) and Discrete-Event Simulation (DES) using Python and SimPy. Patient agents track required and completed examinations, while station agents manage queues and servers. A coordinator ensures consistent event ordering. Inspired by matched-input simulation experiments [4], separate random streams fix arrivals, packages, sex and service durations for future policy comparisons.

## Performance Verification

The student reports that Model 0 passed independent acceptance on 30 November 2026. For Model 1, all applicable I1–I9 checks passed on the ordered event logs of all 90 FCFS days. The audit covered capacity, patient state, route eligibility, visit ownership, timing, FCFS order and final drain. All 24,348 admitted patients departed, completing 118,054 examinations.

Figure 2 shows one day at 35 patients/hour (seed 7). By the admission cutoff at minute 480, 265 of 285 patients had departed and 20 remained. The final patient left at minute 516.74, giving a clearance time of 36.74 minutes.

## Comparison & Evaluation

Each demand level used 30 independently seeded days (seeds 1–30). Figure 4 shows means across days with 95% confidence intervals. At 20, 35 and 45 patients/hour, mean total waiting per patient was 0.81, 5.62 and 39.05 minutes, respectively. At 45/hour, the mean of the daily 95th-percentile waits reached 73.02 minutes. Mean time to clear the centre after cutoff rose from 13.48 to 23.55 to 91.99 minutes across the three demand levels.

ECG was the most heavily used station at every demand level (Figure 5). Its two servers were occupied for 50.21%, 86.95% and 98.30% of available server-minutes during minutes 0–480. This near-saturation identifies ECG as a likely bottleneck in the high-demand scenario.

## Conclusion & Plan for S2

In the simulated high-demand scenario, an average of 58.27 patients remained at the admission cutoff. The FCFS baseline provides a reference for testing whether another queue rule can reduce waiting with the same capacity. RQ2 remains planned (Figure 3). The next step is to select a rule and compare it with FCFS on matched days, holding arrivals, routes and service needs fixed. The scenario has yet to be calibrated or validated against operating data from a daily centre.

## References

[1] C. K. Y. Lin, T. W. C. Ling, and W. K. Yeung, “Resource allocation and outpatient appointment scheduling using simulation optimization,” *Journal of Healthcare Engineering*, vol. 2017, no. 1, 2017, Art. no. 9034737, doi: [10.1155/2017/9034737](https://doi.org/10.1155/2017/9034737).

[2] M. Chen, O. Baron, A. Mandelbaum, J. Wang, G. B. Yom-Tov, and N. Arber, “Frontiers in operations: Waiting experience in open-shop service networks: Improvements via flow analytics and automation,” *Manufacturing & Service Operations Management*, vol. 26, no. 4, pp. 1211–1228, 2024, doi: [10.1287/msom.2022.0590](https://doi.org/10.1287/msom.2022.0590).

[3] M. Lv, X. Zhao, F. Sun, Y. Kong, and X. Wang, “Optimization of batch centralized health examination scheduling considering inter-item transition time and sex differences: An empirical optimization study,” *Health Science Reports*, vol. 9, no. 8, 2026, Art. no. e72912, doi: [10.1002/hsr2.72912](https://doi.org/10.1002/hsr2.72912).

[4] J. R. Munavalli, S. V. Rao, A. Srinivasan, and G. G. van Merode, “An intelligent real-time scheduler for out-patient clinics: A multi-agent system model,” *Health Informatics Journal*, vol. 26, no. 4, pp. 2383–2406, 2020, doi: [10.1177/1460458220905380](https://doi.org/10.1177/1460458220905380).

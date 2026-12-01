# Gantt chart

Status as of 2026-12-02. Completed milestones reflect the student acceptance report and the recorded development checks and baseline experiment. Future work windows are planning targets. [Official schedule](../PROJECT_PROGRESS.md)

```mermaid
gantt
    title PSP305 project plan
    dateFormat YYYY-MM-DD
    axisFormat %d %b
    todayMarker off

    section S1 progress and submission
    Model 0 design and research scope revision :done, design, 2026-11-05, 2026-11-11
    Model 0 prototype and tests committed :done, milestone, checkpoint, 2026-11-20, 0d
    Model 0 student independent acceptance :done, milestone, m0_gate, 2026-11-30, 0d
    Model 1 six-station FCFS runner implemented :done, milestone, m1_runner, 2026-12-01, 0d
    Initial integration checks and six stochastic runs recorded :done, milestone, m1_checks, 2026-12-01, 0d
    Applicable Model 1 invariants checked on all 90 days :done, milestone, invariants, 2026-12-01, 0d
    FCFS baseline experiment completed (90 days) :done, milestone, baseline, 2026-12-01, 0d
    Prepare evidence, poster and five-minute video :poster, 2026-11-20, 2026-12-16
    Interim Poster official deadline :crit, milestone, interim, 2026-12-16, 0d

    section Winter holiday targets
    Write introduction, literature review and methods :methods, 2026-12-17, 2027-01-18
    Compare selected RQ2 policies on matched days :rq2, 2027-01-18, 2027-01-25
    Assemble complete Dissertation draft :assemble, 2027-01-26, 2027-01-31
    Review draft, figures and citations :review, 2027-02-01, 2027-02-05
    Send draft to supervisor :milestone, draft, 2027-02-05, 0d

    section Semester 2
    Supervisor feedback and targeted follow-up :followup, 2027-02-22, 2027-03-22
    Run sensitivity analysis and interpret policy comparisons :sensitivity, 2027-02-22, 2027-03-22
    Prepare Oral Project Demonstration :demo_prep, after followup, 14d
    Oral Project Demonstration official deadline :crit, milestone, demo, 2027-04-05, 0d
    Revise Dissertation and check evidence :revision, 2027-04-06, 2027-05-09
    Dissertation official deadline :crit, milestone, final_due, 2027-05-09, 0d
```

## Milestones

| Date | Milestone |
| --- | --- |
| 2026-12-01 | Completed the applicable I1–I9 checks and the 90-day FCFS baseline experiment. |
| **2026-12-16 12:00** | Official Interim Poster and video submission deadline. |
| 2027-01-25 | Target for first RQ2 results, after checking the Model 1 baseline and agreeing the comparison policy and experiment design. |
| 2027-01-31 | Target for a complete Dissertation draft with traceable results, sources and clearly stated limitations. |
| **2027-02-05** | Internal target to send the draft to the supervisor before Lunar New Year. |
| **2027-04-05 23:59** | Official Oral Project Demonstration deadline. |
| **2027-05-09 23:59** | Official Dissertation deadline. |

If data access or verification delays the comparison, record the scope change and base the draft on the available evidence. [Project progress](../PROJECT_PROGRESS.md)

# health-exam-mas

**Multi-Agent Simulation and Comparative Evaluation of Queue Scheduling Policies for Daily Health Examination Centres** — PSP305 Final Year Project. Patient and station agents run on a Python + SimPy discrete-event clock. Queue Scheduling selects the next waiting patient; Routing selects the patient's next examination station.

**Model 1 V1.1 is the accepted FCFS experimental baseline for Model 2 and Model 3.** Its six-station FCFS baseline uses matched arrival profiles, four patient packages, legal routes and directed travel. Stage 6 completed all 450 exploratory E3/E4 scenario-days, and the archived checks passed. The student confirmed [independent Stage 7 acceptance](docs/VERIFICATION.md#stage-7-student-acceptance) on 2026-12-15. V1.1 development is complete. Model 0 Gate 1 passed on 2026-11-30 according to the student's independent report. The 90 V1.0 scenario-days remain available as the frozen historical baseline. [Project progress](PROJECT_PROGRESS.md) · [V1.1 execution record](docs/VERIFICATION.md#stage-6-execution-record) · [V1.0 results](experiments/model1_fcfs/)

## Set up and replay one V1.1 day

From the repository root in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PYTHONPATH = 'src'
@'
from zipfile import ZipFile

from health_exam_mas.model1_fcfs import run_model1_fcfs
from health_exam_mas.model1_spatial import Stage3DayInputs

with ZipFile("experiments/model1_v11/results/E3-A1-35.zip") as archive:
    day = Stage3DayInputs.from_json(archive.read("61000/inputs.json").decode("utf-8"))
trace = run_model1_fcfs(day_inputs=day).records
print(sum(event.event_type == "DEPARTURE" for event in trace), trace[-1].sim_time)
'@ | .\.venv\Scripts\python.exe -B -
```

The example replays the archived poster day and prints the number of departures and the final event time in minutes. Reuse `day` to replay the same arrivals, routes, service durations and travel times. The [Stage 6 archive](experiments/model1_v11/results/) contains the data used for the Interim Poster.

## Documents

- [Research questions, method and P01–P18 literature](docs/RESEARCH.md)
- [Model 0 contract and Model 1 scenario](docs/MODEL_SPEC.md)
- [T01–T10, I1–I9 and actual verification status](docs/VERIFICATION.md)
- [Current progress and next work](PROJECT_PROGRESS.md)
- [Collaboration guidance](AGENTS.md)
- [Interim Poster materials](poster/README.md)

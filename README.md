# health-exam-mas

**Multi-Agent Simulation and Comparative Evaluation of Queue Scheduling Policies for Daily Health Examination Centres** — PSP305 Final Year Project. Patient and station agents run on a Python + SimPy discrete-event clock. Queue Scheduling selects the next waiting patient; Routing selects the patient's next examination station.

Model 0's coordinated A/B/C FCFS baseline passed student independent Gate 1 on 2026-11-30 **according to the student**; that run's independent logs were not committed. The Model 1 V1.0 FCFS runner replays reproducible daily inputs through the six-station centre. See [progress](PROJECT_PROGRESS.md) and [verification](docs/VERIFICATION.md) for evidence boundaries.

## Set up and inspect the current implementation

From the repository root in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider -o pythonpath=src tests/test_model1_fcfs.py
$env:PYTHONPATH = 'src'
@'
from health_exam_mas.model1_config import default_model1_config
from health_exam_mas.model1_fcfs import run_model1_fcfs
from health_exam_mas.model1_inputs import generate_day_inputs

config = default_model1_config()
day = generate_day_inputs(config, seed=42)
trace = run_model1_fcfs(config, day).records
print(sum(event.event_type == "DEPARTURE" for event in trace), trace[-1].sim_time)
'@ | .\.venv\Scripts\python.exe -B -
```

The example prints the number of departures and the final event time in minutes. Reuse `day` to replay the same arrivals and service durations.

## Documents

- [Research questions, method and P01–P18 literature](docs/RESEARCH.md)
- [Model 0 contract and Model 1 scenario](docs/MODEL_SPEC.md)
- [T01–T10, I1–I9 and actual verification status](docs/VERIFICATION.md)
- [Current progress and next work](PROJECT_PROGRESS.md)
- [Collaboration guidance](AGENTS.md)
- [Interim Poster materials](poster/README.md)

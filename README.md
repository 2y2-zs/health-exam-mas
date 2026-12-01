# health-exam-mas

**Multi-Agent Simulation and Comparative Evaluation of Queue Scheduling Policies for Daily Health Examination Centres** — PSP305 Final Year Project. Patient and station agents run on a Python + SimPy discrete-event clock. Queue Scheduling selects the next waiting patient; Routing selects the patient's next examination station.

Model 0's coordinated A/B/C FCFS baseline passed student independent Gate 1 on 2026-11-30 **according to the student**; that run's independent logs were not committed. Model 1 V1.0 currently provides the six-station configuration and reproducible stochastic day inputs. A complete Model 1 runner and policy comparisons are still in development. See [progress](PROJECT_PROGRESS.md) and [verification](docs/VERIFICATION.md) for evidence boundaries.

## Set up and inspect the current implementation

From the repository root in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider -o pythonpath=src tests/test_model1_arrivals.py tests/test_model1_patient_arrivals.py tests/test_model1_service_inputs.py tests/test_model1_day_inputs.py
.\.venv\Scripts\python.exe -B -c "import sys; sys.path.insert(0, 'src'); from health_exam_mas.model1_config import default_model1_config; from health_exam_mas.model1_inputs import generate_day_inputs; print(len(generate_day_inputs(default_model1_config(), seed=42).arrivals))"
```

The final line generates **inputs**, not a completed centre simulation. Model 0's formal entry is `MultiStationCoordinator.run()`; the Native path remains a historical comparison prototype.

## Documents

- [Research questions, method and P01–P18 literature](docs/RESEARCH.md)
- [Model 0 contract and Model 1 scenario](docs/MODEL_SPEC.md)
- [T01–T10, I1–I9 and actual verification status](docs/VERIFICATION.md)
- [Current progress and next work](PROJECT_PROGRESS.md)
- [Collaboration guidance](AGENTS.md)
- [Interim Poster materials](poster/README.md)

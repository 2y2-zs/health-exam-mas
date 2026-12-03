"""Stage 5 coverage gaps: isolated benchmark measurements and crossed centre configurations."""
from dataclasses import asdict, replace
from hashlib import sha256
import json

import pytest

from experiments.model1_verification.benchmark import assessment, measure, targets
from health_exam_mas.model0 import PackageConfig
from health_exam_mas.model1_analysis import analyse_performance
from health_exam_mas.model1_config import default_model1_config
from health_exam_mas.model1_fcfs import run_model1_fcfs
from health_exam_mas.model1_inputs import ArrivalInput, DayInputs
from health_exam_mas.model1_spatial import T0, T1, generate_stage3_day_inputs
from health_exam_mas.model1_v11 import PatientRouteRules, V11DayInputs


def test_p11_effective_capacity_and_conditional_means():
    cfg = default_model1_config()
    assert cfg.station_capacities == {"BD":3, "ECG":2, "IM":1, "OPH":1, "XR":1, "US":4}
    for sex, us_mean in (("M",7.32), ("F",11.37)):
        assert {s:cfg.service_mean_minutes(s,sex) for s in cfg.station_capacities} == {
            "BD":.8, "ECG":3., "IM":1.25, "OPH":1.3, "XR":1., "US":us_mean}


@pytest.mark.parametrize("demand,seed,profile,route,travel,us,cvs", [
    (20,901,"A0","R0",T0,.25,{}),
    (35,902,"A1","R1",T1,.25,{}),
    (45,903,"A2","R2",T1,.75,{"ECG":.4,"US":.4,"IM":.1}),
    (0,904,"A2","R1",T1,.75,{}),
])
def test_integrated_gate_day(demand, seed, profile, route, travel, us, cvs):
    cfg = default_model1_config(arrival_rate_per_hour=demand)
    options = dict(profile=profile, rules=PatientRouteRules(mode=route,us_probability=us),
                   travel=travel, station_cvs=cvs)
    day = generate_stage3_day_inputs(cfg,seed,**options)
    encoded = day.to_json()
    assert generate_stage3_day_inputs(cfg,seed,**options).to_json() == encoded
    restored = V11DayInputs.from_json(encoded)
    events = run_model1_fcfs(day_inputs=day).records
    assert run_model1_fcfs(day_inputs=restored).records == events
    system, = analyse_performance(events,restored,scenario_id=f"E1-{seed}")["system"]
    assert system["completed"] == system["admitted"] == len(day.arrivals)
    assert system["released_visits"] == len(day.service_minutes)
    # Input and trace fingerprints from an independent checkout of Stage 3 e3319c6.
    historical = {
        901: ("17da989f58459e114c3dbf038717a6e94d1d57de30cb6990dbb548416c946f89",
              "0a2aa2eb0f4b188cd01aa7d4bc48279932ec9383c6fd3a701c4ddc36b1da6a6c"),
        902: ("d1f2a553964b785500eca5057abc83e84a8c92cb9c91286fd19a060b042896e3",
              "17fdaa6f56a668d3ad5a163ce36b6485616f8993df1e1a6631de973053665d80"),
    }
    if seed in historical:
        trace = json.dumps([asdict(e) for e in events], sort_keys=True).encode()
        assert (sha256(encoded.encode()).hexdigest(), sha256(trace).hexdigest()) == historical[seed]
    print("gate", seed, system["admitted"], system["released_visits"], system["patients_remaining_at_cutoff"],
          round(system["clearance_min"],5), len(events))


def test_mm_targets_and_interval_verdicts():
    assert targets(1,.5,1) == pytest.approx(dict(wait_min=1,queue_length=.5,cycle_min=2,utilisation=.5))
    assert targets(2,1,1) == pytest.approx(dict(wait_min=1/3,queue_length=1/3,cycle_min=4/3,utilisation=.5))
    assert assessment(.98,1.02,.02,1.) == "Passed"
    assert assessment(.94,1.06,.06,1.) == "Inconclusive"
    assert assessment(1.02,1.06,.02,1.) == "Inconclusive"
    assert assessment(1.06,1.08,.01,1.) == "Failed"


def test_fixed_window_clips_exposure_but_follows_arrival_cohort():
    cfg = replace(default_model1_config(), station_capacities={"Q":1},
                  packages={"single":PackageConfig(frozenset({"Q"}),("Q",),frozenset())})
    # [1,3): p1 is a carry-in. p2 enters at 1, waits until 4 and departs at 6.
    # p3 arrives at the excluded right endpoint, behind p2.
    arrivals = tuple(ArrivalInput(f"p{i}",a,i,"single","M") for i,a in enumerate((0.,1.,3.),1))
    day = DayInputs(arrivals,{("p1","Q"):4., ("p2","Q"):2., ("p3","Q"):1.})
    row, = measure(run_model1_fcfs(cfg,day).records,1,{"test":(1.,3.)})
    assert [row[k] for k in ("cohort","wait_min","cycle_min","queue_length","utilisation")] == [1,3,5,1,1]

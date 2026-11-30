from dataclasses import replace

import pytest

from health_exam_mas.model1_config import default_model1_config
from health_exam_mas.model1_inputs import ArrivalInput, DayInputs, generate_day_inputs


def test_day_inputs_replay_and_cover_all_required_visits():
    config = default_model1_config()
    inputs = generate_day_inputs(config, seed=42)

    assert inputs == generate_day_inputs(config, seed=42)
    assert inputs.arrivals != generate_day_inputs(config, seed=43).arrivals
    assert inputs.service_minutes.keys() == {
        (patient.patient_id, station_id)
        for patient in inputs.arrivals
        for station_id in config.packages[patient.package_name].required_tests
    }


def test_package_mix_can_change_without_changing_arrival_and_sex_inputs():
    config = default_model1_config()
    original = generate_day_inputs(config, seed=42)
    all_p3 = generate_day_inputs(
        replace(config, package_probabilities={"P1": 0.0, "P2": 0.0, "P3": 1.0}), seed=42
    )

    assert {patient.package_name for patient in all_p3.arrivals} == {"P3"}
    assert all_p3.arrivals == tuple(
        replace(patient, package_name="P3") for patient in original.arrivals
    )


def test_shared_service_table_is_read_only_and_independent_of_the_source_dict():
    arrivals = (ArrivalInput("p1", 1.0, 1, "P1", "F"),)
    visit = ("p1", "BD")
    durations = {visit: 0.8}
    inputs = DayInputs(arrivals=arrivals, service_minutes=durations)

    durations[visit] = 3.0
    assert inputs.arrivals == arrivals
    assert inputs.service_minutes[visit] == 0.8
    with pytest.raises(TypeError):
        inputs.service_minutes[visit] = 2.0


def test_empty_admission_window_produces_an_empty_plan():
    config = replace(default_model1_config(), admission_horizon_minutes=0.0)

    assert generate_day_inputs(config, seed=42) == DayInputs(arrivals=(), service_minutes={})

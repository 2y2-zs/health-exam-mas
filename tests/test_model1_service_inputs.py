from dataclasses import replace
from math import isfinite
from random import Random
from unittest.mock import Mock

import pytest

from health_exam_mas.model1_config import default_model1_config
from health_exam_mas.model1_inputs import ArrivalInput, generate_service_durations


ARRIVALS = (
    ArrivalInput("p1", 1.5, 1, "P1", "F"),
    ArrivalInput("p2", 2.0, 2, "P3", "M"),
    ArrivalInput("p3", 4.0, 3, "P3", "F"),
)


def test_gamma_parameters_and_exact_visit_coverage():
    rng = Mock(spec=Random)
    rng.gammavariate.side_effect = lambda shape, scale: shape * scale
    baseline_means = {"BD": 0.8, "ECG": 3.0, "IM": 1.25, "OPH": 1.3}
    expected = {
        (patient_id, station_id): mean
        for patient_id in ("p1", "p2", "p3")
        for station_id, mean in baseline_means.items()
    }
    expected.update({("p2", "XR"): 1.0, ("p3", "XR"): 1.0, ("p2", "US"): 7.32, ("p3", "US"): 11.37})

    durations = generate_service_durations(default_model1_config(), ARRIVALS, rng)

    assert durations == pytest.approx(expected)
    for visit, draw in zip(durations, rng.gammavariate.call_args_list, strict=True):
        assert draw.args == pytest.approx((25.0, expected[visit] / 25.0))


def test_service_inputs_replay_in_registration_order():
    config = default_model1_config()
    first = generate_service_durations(config, ARRIVALS, Random(46))
    replay = generate_service_durations(config, reversed(ARRIVALS), Random(46))

    assert first == replay
    assert all(isfinite(minutes) and minutes > 0.0 for minutes in first.values())


@pytest.mark.parametrize("cv", [0.0, -0.2, float("nan"), 1e-250, 9e-155, 1e250])
def test_invalid_gamma_cv_is_rejected_before_sampling(cv):
    config = replace(default_model1_config(), service_cv=cv)
    rng = Mock(spec=Random)

    with pytest.raises(ValueError, match="Service CV"):
        generate_service_durations(config, ARRIVALS, rng)

    rng.gammavariate.assert_not_called()


@pytest.mark.parametrize("mean", [float("nan"), 0.0])
def test_validating_later_profiles_does_not_consume_draws(mean):
    config = default_model1_config()
    means = {**config.service_means_minutes, ("US", "F"): mean}
    rng = Mock(spec=Random)

    with pytest.raises(ValueError, match="Service mean for 'US'"):
        generate_service_durations(replace(config, service_means_minutes=means), ARRIVALS, rng)

    rng.gammavariate.assert_not_called()


def test_duplicate_patient_id_cannot_overwrite_service_inputs():
    rng = Mock(spec=Random)

    with pytest.raises(ValueError, match="Duplicate patient ID"):
        generate_service_durations(default_model1_config(), (*ARRIVALS, ARRIVALS[-1]), rng)

    rng.gammavariate.assert_not_called()


def test_invalid_sample_is_not_returned_as_a_service_duration():
    rng = Mock(spec=Random)
    rng.gammavariate.return_value = 0.0

    with pytest.raises(RuntimeError, match="Invalid sampled service duration"):
        generate_service_durations(default_model1_config(), ARRIVALS, rng)

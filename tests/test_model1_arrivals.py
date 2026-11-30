from dataclasses import replace
from random import Random
from unittest.mock import Mock, call

import pytest

from health_exam_mas.model1_config import default_model1_config
from health_exam_mas.model1_inputs import generate_arrival_times


@pytest.mark.parametrize("rate", [20.0, 35.0, 45.0])
def test_arrivals_are_ordered_and_reproducible(rate):
    config = default_model1_config(arrival_rate_per_hour=rate)
    times = generate_arrival_times(config, Random(42))

    assert times == generate_arrival_times(config, Random(42))
    assert 0.0 < times[0] <= times[-1] <= config.admission_horizon_minutes
    assert all(first < second for first, second in zip(times, times[1:]))


@pytest.mark.parametrize(
    ("intervals", "expected"),
    [
        ([479.0, 1.0], [479.0, 480.0]),
        ([479.0, 1.0001], [479.0]),
    ],
)
def test_arrival_cutoff_is_inclusive_and_uses_minutes(intervals, expected):
    rng = Mock(spec=Random)
    rng.expovariate.side_effect = intervals

    assert generate_arrival_times(default_model1_config(), rng) == expected
    assert rng.expovariate.call_args_list == [call(35.0 / 60.0)] * 2


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"arrival_rate_per_hour": 0.0}, "Arrival rate"),
        ({"arrival_rate_per_hour": float("inf")}, "Arrival rate"),
        ({"admission_horizon_minutes": -1.0}, "Admission horizon"),
        ({"admission_horizon_minutes": float("nan")}, "Admission horizon"),
    ],
)
def test_invalid_arrival_inputs_are_rejected_before_sampling(overrides, message):
    rng = Mock(spec=Random)
    config = replace(default_model1_config(), **overrides)

    with pytest.raises(ValueError, match=message):
        generate_arrival_times(config, rng)

    rng.expovariate.assert_not_called()

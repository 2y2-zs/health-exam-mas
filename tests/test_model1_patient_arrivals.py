from dataclasses import replace
from random import Random

import pytest

from health_exam_mas.model1_config import default_model1_config
from health_exam_mas.model1_inputs import generate_arrival_times, generate_patient_arrivals


def _generate(config, *, sex_seed=44):
    return generate_patient_arrivals(
        config, arrival_rng=Random(42), package_rng=Random(43), sex_rng=Random(sex_seed)
    )


def test_patient_arrivals_replay_in_registration_order():
    config = default_model1_config()
    arrivals = _generate(config)

    assert arrivals == _generate(config)
    assert [patient.at for patient in arrivals] == generate_arrival_times(config, Random(42))
    assert [patient.patient_rank for patient in arrivals] == list(range(1, len(arrivals) + 1))
    assert len({patient.patient_id for patient in arrivals}) == len(arrivals)
    assert {patient.package_name for patient in arrivals} <= config.packages.keys()
    assert {patient.sex for patient in arrivals} <= config.sex_probabilities.keys()


def test_seeded_draws_ignore_categorical_mapping_order():
    config = default_model1_config()
    reordered = replace(
        config,
        package_probabilities=dict(reversed(list(config.package_probabilities.items()))),
        sex_probabilities=dict(reversed(list(config.sex_probabilities.items()))),
    )

    assert _generate(config) == _generate(reordered)


def test_sex_seed_does_not_change_arrivals_or_packages():
    config = default_model1_config()
    original = _generate(config)
    changed = _generate(config, sex_seed=45)

    assert [p.sex for p in original] != [p.sex for p in changed]
    assert original == tuple(
        replace(patient, sex=old.sex) for patient, old in zip(changed, original, strict=True)
    )


def test_enabled_categories_receive_all_draws():
    config = replace(
        default_model1_config(),
        package_probabilities={"P1": 0.0, "P2": 0.0, "P3": 1.0},
        sex_probabilities={"M": 0.0, "F": 1.0},
    )

    assert {(p.package_name, p.sex) for p in _generate(config)} == {("P3", "F")}


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"package_probabilities": {"P1": 1.0}}, "match the configured packages"),
        ({"package_probabilities": {"P1": -0.2, "P2": 0.6, "P3": 0.6}}, "finite and in"),
        ({"sex_probabilities": {"M": 0.6, "F": 0.5}}, "sum to one"),
    ],
)
def test_invalid_patient_probabilities_are_rejected(overrides, message):
    with pytest.raises(ValueError, match=message):
        _generate(replace(default_model1_config(), **overrides))


def test_shared_random_generator_is_rejected_before_sampling():
    shared = Random(42)
    initial_state = shared.getstate()

    with pytest.raises(ValueError, match="separate random generators"):
        generate_patient_arrivals(
            default_model1_config(), arrival_rng=shared, package_rng=shared, sex_rng=Random(44)
        )

    assert shared.getstate() == initial_state

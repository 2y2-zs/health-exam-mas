"""E1 Stage 2 contracts and fixed-seed, input-only stochastic diagnostics."""

import json
from collections import defaultdict
from dataclasses import asdict, replace
from fractions import Fraction
from hashlib import sha256
from math import log, sqrt

import numpy as np
import pytest
from scipy.special import gammainc

from health_exam_mas.model1_analysis import analyse_day
from health_exam_mas.model1_config import default_model1_config
from health_exam_mas.model1_fcfs import run_model1_fcfs
from health_exam_mas.model1_stochastic import (
    Stage2DayInputs, arrival_time, cumulative_intensity, gamma_parameters,
    generate_stage2_day_inputs, service_time, shared_arrival_quantiles,
)
from health_exam_mas.model1_v11 import PUBLIC_ROUTE, PatientRouteRules, V11DayInputs, generate_v11_day_inputs


RATES_35 = {"A0": np.full(8, 35.), "A1": np.array([60, 55, 45, 35, 30, 25, 20, 10]),
            "A2": (280 / 150) * np.array([46, 66, 28, 10, 0, 0, 0, 0])}


@pytest.mark.parametrize("profile", RATES_35)
@pytest.mark.parametrize("demand", [0, 20, 35, 45, 12.75])
def test_all_hour_boundaries_and_fixed_quantiles(profile, demand):
    rates = RATES_35[profile] * (demand / 35)
    expected = np.r_[0, np.cumsum(rates)]
    for h, mass in enumerate(expected):
        assert cumulative_intensity(profile, demand, 60 * h) == pytest.approx(mass)
    assert expected[-1] == pytest.approx(8 * demand)
    u = 0.
    for hour, weight in enumerate(RATES_35[profile]):
        if weight == 0:
            assert cumulative_intensity(profile, demand, hour * 60 + 30) == pytest.approx(8 * demand)
            continue
        assert arrival_time(profile, u) == pytest.approx(60 * hour)
        assert arrival_time(profile, u + .25 * weight / 280) == pytest.approx(60 * hour + 15)
        u += weight / 280
    assert arrival_time(profile, 1.) == (240 if profile == "A2" else 480)
    assert arrival_time(profile, np.nextafter(1., 0.)) <= (240 if profile == "A2" else 480)


@pytest.mark.parametrize("profile,weights", [
    ("A0", [1] * 8), ("A1", [60, 55, 45, 35, 30, 25, 20, 10]), ("A2", [46, 66, 28, 10])
])
def test_boundary_quantile_and_adjacent_floats(profile, weights):
    for h in range(1, len(weights)):
        u = float(Fraction(sum(weights[:h]), sum(weights)))
        assert arrival_time(profile, u) == 60 * h
        assert arrival_time(profile, np.nextafter(u, 0.)) < 60 * h
        assert 60 * h <= arrival_time(profile, np.nextafter(u, 1.)) < 60 * (h + 1)
    assert arrival_time(profile, np.nextafter(1., 0.)) < 60 * len(weights)


@pytest.mark.parametrize("cv", [.1, .2, .4, 1.])
def test_gamma_parameters_and_fixed_quantiles(cv):
    mean = 7.32
    assert gamma_parameters(mean, cv) == pytest.approx((1 / cv**2, mean * cv**2))
    for u in (.001, .25, .5, .999):
        x = service_time(mean, cv, u)
        assert gammainc(1 / cv**2, x / (mean * cv**2)) == pytest.approx(u, abs=2e-14)
        if cv == 1:
            assert x == pytest.approx(-mean * np.log1p(-u))


@pytest.mark.parametrize("mean,cv,u", [(0,.2,.5), (float("inf"),.2,.5), (1,0,.5),
    (1,-.2,.5), (1,float("nan"),.5), (1,1e-300,.5), (1,.2,0), (1,.2,1)])
def test_invalid_gamma_inputs(mean, cv, u):
    with pytest.raises(ValueError):
        service_time(mean, cv, u)


def test_invalid_profiles_demand_horizon_and_cvs_even_on_an_empty_day():
    cfg = default_model1_config(arrival_rate_per_hour=0)
    for invalid in (-1., float("inf"), float("nan")):
        with pytest.raises(ValueError):
            shared_arrival_quantiles(invalid, 1)
    for u in (-.01, 1.01, float("nan")):
        with pytest.raises(ValueError):
            arrival_time("A1", u)
    for kw in ({"profile": "A3"}, {"station_cvs": {"NEW": .2}}, {"station_cvs": {"US": 0}}):
        with pytest.raises(ValueError):
            generate_stage2_day_inputs(cfg, 1, **kw)
    with pytest.raises(ValueError):
        generate_stage2_day_inputs(replace(cfg, admission_horizon_minutes=240), 1)


@pytest.mark.parametrize("profile", RATES_35)
def test_empty_day(profile):
    for demand in (0, .00001):
        cfg = default_model1_config(arrival_rate_per_hour=demand)
        day = generate_stage2_day_inputs(cfg, 0, profile=profile)
        assert day.arrivals == day.arrival_quantiles == ()
        assert day.service_minutes == day.service_quantiles == {}
        assert run_model1_fcfs(cfg, V11DayInputs.from_json(day.to_json())).records == []


def test_matching_profiles_json_and_ordered_trace():
    cfg = default_model1_config()
    days = {p: generate_stage2_day_inputs(cfg, 7, profile=p) for p in RATES_35}
    a0 = days["A0"]
    assert dict(a0.centre.station_cvs) == dict.fromkeys(PUBLIC_ROUTE, .2)
    for profile in reversed(RATES_35):
        day = days[profile]
        assert generate_stage2_day_inputs(cfg, 7, profile=profile).to_json() == day.to_json()
        assert day.arrival_quantiles == a0.arrival_quantiles
        assert [replace(p, at=q.at) for p, q in zip(day.arrivals, a0.arrivals, strict=True)] == list(a0.arrivals)
        assert day.service_quantiles == a0.service_quantiles
        assert day.service_minutes == a0.service_minutes
        assert (day.arrivals == a0.arrivals) == (profile == "A0")
        restored = V11DayInputs.from_json(day.to_json())
        assert isinstance(restored, Stage2DayInputs) and restored == day
        assert restored.centre.as_config() == cfg
        records = run_model1_fcfs(restored.centre.as_config(), restored).records
        assert records == run_model1_fcfs(cfg, day).records
        daily, _ = analyse_day(records, cfg, day)
        assert daily["admitted"] == len(day.arrivals) and daily["released_visits"] == len(day.service_minutes)


def test_matched_cv_route_and_package_changes():
    cfg = default_model1_config()
    day = generate_stage2_day_inputs(cfg, 7)
    for cv in (.1, .4, 1.):
        other = generate_stage2_day_inputs(cfg, 7, station_cvs={"ECG": cv})
        assert other.arrivals == day.arrivals and other.service_quantiles == day.service_quantiles
        for k, x in day.service_minutes.items():
            if k[1] == "ECG":
                assert other.service_minutes[k] == service_time(3., cv, day.service_quantiles[k])
                assert other.service_minutes[k] != x
            else:
                assert other.service_minutes[k] == x
    for rules in (PatientRouteRules(mode="R2"), PatientRouteRules(xr_probability=0, us_probability=1)):
        other = generate_stage2_day_inputs(cfg, 7, rules=rules)
        for p, q in zip(day.arrivals, other.arrivals, strict=True):
            assert (p.patient_id, p.at, p.xr_mark, p.us_mark, p.sex_mark) == (
                q.patient_id, q.at, q.xr_mark, q.us_mark, q.sex_mark)
        common = day.service_minutes.keys() & other.service_minutes.keys()
        assert common
        for k in common:
            assert other.service_quantiles[k] == day.service_quantiles[k]
            assert other.service_minutes[k] == day.service_minutes[k]
    assert generate_stage2_day_inputs(cfg, 7).to_json() == day.to_json()


def test_json_rejects_inconsistent_latent_service_input():
    cfg = default_model1_config()
    record = json.loads(generate_stage2_day_inputs(cfg, 7).to_json())
    record["service_minutes"]["p1"]["BD"] *= 2
    with pytest.raises(ValueError, match="disagrees with its quantile"):
        V11DayInputs.from_json(json.dumps(record))


def test_stage1_byte_compatibility():
    cfg = default_model1_config()
    day = generate_v11_day_inputs(cfg, 7)
    raw = day.to_json()
    # Fingerprints obtained at the Stage 1 parent before the shared-code extraction.
    assert sha256(raw.encode()).hexdigest() == "f14efdb9035e631269372666259966139b3dfecefe98f34b974133def30ee91b"
    restored = V11DayInputs.from_json(raw)
    assert type(restored) is V11DayInputs
    records = [asdict(e) for e in run_model1_fcfs(cfg, restored).records]
    assert sha256(json.dumps(records, sort_keys=True).encode()).hexdigest() == (
        "2786c574759b800d95dcc1eae98126151fe24c8017268dac1836f939a2d271e2")


# Predeclared: 512 independent input seeds per demand, six SE for count moments
# and correlations, pooled uniform-CDF DKW tolerance with alpha = 1e-6.
@pytest.mark.parametrize("demand", [20, 35, 45])
def test_arrival_diagnostics(demand):
    n, mu = 512, 8 * demand
    samples = [shared_arrival_quantiles(demand, seed) for seed in range(n)]
    counts = np.array([len(u) for u in samples])
    assert abs(counts.mean() - mu) <= 6 * sqrt(mu / n)
    assert abs(counts.var(ddof=1) - mu) <= 6 * sqrt(mu / n + 2 * mu**2 / (n - 1))
    print(f"d={demand}: daily mean={counts.mean():.3f}, variance={counts.var(ddof=1):.3f}")
    for profile, base in RATES_35.items():
        # Reconstruct quantiles from independently specified bin masses.
        masses = base / 280
        prefix = np.r_[0, masses.cumsum()]
        rows, transformed = [], []
        for quantiles in samples:
            times = np.array([arrival_time(profile, u) for u in quantiles])
            hours = (times / 60).astype(int)
            rows.append(np.bincount(hours, minlength=8))
            us = prefix[hours] + masses[hours] * (times / 60 - hours)
            np.testing.assert_allclose(us, quantiles, rtol=0, atol=8e-16)
            transformed.extend(us)
        rows = np.asarray(rows)
        rates = base * demand / 35
        assert np.all(np.abs(rows.mean(axis=0) - rates) <= 6 * np.sqrt(rates / n))
        corr = np.corrcoef(rows[:, rates > 0], rowvar=False)
        max_r = np.max(np.abs(corr - np.eye(len(corr))))
        assert max_r < 6 / sqrt(n - 1)
        us = np.sort(transformed)
        ranks = np.arange(1, len(us) + 1) / len(us)
        ks = max(np.max(ranks - us), np.max(us - (ranks - 1 / len(us))))
        assert ks <= sqrt(log(2e6) / (2 * len(us)))
        print(f"{profile}: hourly={rows.mean(axis=0).round(3)}, max|r|={max_r:.4f}, D={ks:.5f}")


def test_service_diagnostics():
    # 32 input-only days. Six SE for the Gamma mean and the delta-method
    # sample CV (including Gamma skewness and kurtosis); all draws positive.
    cfg = default_model1_config()
    cvs = dict(zip(PUBLIC_ROUTE, [.1, .2, .4, 1., .2, .4], strict=True))
    groups = defaultdict(list)
    for seed in range(32):
        day = generate_stage2_day_inputs(cfg, seed, station_cvs=cvs)
        for p in day.arrivals:
            for s in p.route:
                groups[s, p.sex if s == "US" else ""].append(day.service_minutes[p.patient_id, s])
    assert len(groups) == 7
    for (s, sex), values in sorted(groups.items()):
        n = len(values)
        mean, cv = cfg.service_mean_minutes(s, sex), cvs[s]
        sample_mean = np.mean(values)
        sample_cv = np.std(values, ddof=1) / sample_mean
        assert min(values) > 0
        assert abs(sample_mean - mean) <= 6 * mean * cv / sqrt(n)
        assert abs(sample_cv - cv) <= 6 * cv * sqrt((1 + cv**2) / (2 * n))
        print(f"{s} {sex}: n={n}, mean={sample_mean:.5f}, CV={sample_cv:.5f}")

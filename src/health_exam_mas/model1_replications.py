"""Equal-day and paired Student-t summaries of keyed daily metric rows."""

from math import isfinite, sqrt
from numbers import Real
from statistics import mean, stdev

from scipy.stats import t


def _sample(rows, metric):
    """Accept one daily table/stratum and exactly one row per independent day."""
    values = {}
    identity = None
    for row in rows:
        if "patient_id" in row or "patients_in_centre" in row:
            raise ValueError("Expected daily estimates, not individual observations")
        group = {k: row[k] for k in ("station_id", "package", "period") if k in row}
        current = dict(scenario_id=row["scenario_id"], config_id=row["config_id"], **group)
        if identity is not None and identity != current:
            raise ValueError("Inconsistent scenario, configuration or daily stratum")
        identity = current
        key = row.get("replicate_key")
        if key is None or key in values:
            raise ValueError("Missing or duplicate replicate key")
        if metric not in row:
            raise ValueError(f"Missing daily metric {metric!r}")
        value = row[metric]
        if value is not None and (not isinstance(value, Real) or isinstance(value, bool) or not isfinite(value)):
            raise ValueError(f"Invalid value for {metric!r}")
        values[key] = (float(value) if value is not None else None, row.get("input_id"))
    if identity is None:
        raise ValueError("At least one labelled daily row is required")
    return identity, values


def _estimates(values, near_zero):
    if not isfinite(near_zero) or near_zero < 0:
        raise ValueError("near_zero must be finite and nonnegative")
    sample = [x for x in values if x is not None]
    n = len(sample)
    m = mean(sample) if n else None
    sd = stdev(sample) if n > 1 else None
    half = float(t.ppf(.975, n - 1)) * sd / sqrt(n) if n > 1 else None
    return dict(n_days=len(values), n_contributing=n, near_zero=near_zero, sum_daily_values=sum(sample), mean=m,
                sample_sd=sd, ci95_low=m-half if half is not None else None,
                ci95_high=m+half if half is not None else None, half_width=half,
                relative_half_width=half/abs(m) if half is not None and abs(m) > near_zero else None)


def summarise_replications(rows, metric, *, near_zero=1e-12):
    identity, values = _sample(rows, metric)
    return dict(**identity, metric=metric, **_estimates([value for value, _ in values.values()], near_zero))


def paired_comparison(reference, comparison, metric, *, near_zero=1e-12):
    """Comparison minus reference, matched by replicate key before inference."""
    base, left = _sample(reference, metric)
    alt, right = _sample(comparison, metric)
    if left.keys() != right.keys():
        raise ValueError("Incomplete replicate pairing")
    if base["scenario_id"] == alt["scenario_id"]:
        raise ValueError("Expected distinct scenario IDs")
    strata = {k: v for k, v in base.items() if k not in ("scenario_id", "config_id")}
    if strata != {k: v for k, v in alt.items() if k not in ("scenario_id", "config_id")}:
        raise ValueError("Paired metric strata differ")
    key = dict(reference_id=base["scenario_id"], comparison_id=alt["scenario_id"],
               reference_config_id=base["config_id"], comparison_config_id=alt["config_id"], metric=metric, **strata)
    differences = []
    for seed, (x, left_id) in left.items():
        y, right_id = right[seed]
        difference = y-x if x is not None and y is not None else None
        differences.append(dict(**key, replicate_key=seed, reference_input_id=left_id, comparison_input_id=right_id,
                                reference=x, comparison=y, difference=difference))
    summary = _estimates([row["difference"] for row in differences], near_zero)
    return dict(differences=differences, summary={**key, **summary})

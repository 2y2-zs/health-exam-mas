"""Generate exogenous inputs for a Model 1 run."""

from math import isfinite
from random import Random

from .model1_config import Model1Config


def generate_arrival_times(config: Model1Config, rng: Random) -> list[float]:
    """Sample Poisson-process arrival times in minutes through the cutoff."""
    rate_per_minute = config.arrival_rate_per_hour / 60.0
    horizon = config.admission_horizon_minutes
    if not isfinite(rate_per_minute) or rate_per_minute <= 0:
        raise ValueError("Arrival rate must be finite and positive")
    if not isfinite(horizon) or horizon < 0:
        raise ValueError("Admission horizon must be finite and nonnegative")

    arrivals: list[float] = []
    time = 0.0
    while time < horizon:
        next_time = time + rng.expovariate(rate_per_minute)
        if next_time > horizon:
            break
        if not next_time > time:
            raise RuntimeError("Sampled arrival time did not advance")
        arrivals.append(next_time)
        time = next_time
    return arrivals

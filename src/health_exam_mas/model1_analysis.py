"""Audit a Model 1 event trace and measure the complete admitted cohort."""
import json
from collections import defaultdict
from hashlib import sha256
from heapq import heappop, heappush
from itertools import groupby
from math import ceil, isclose, isfinite

import numpy as np

from .model0 import ENTRY_LOCATION
from .model1_v11 import V11DayInputs


def require(condition, message):
    if not condition:
        raise ValueError(message)


PHASE = {"SERVICE_END": 0, "RESOURCE_RELEASE": 1, "ARRIVAL": 2, "ARRIVAL_REJECTED": 2,
         "NEEDS_ROUTING": 3, "DECIDING": 3, "ROUTE_DECISION": 3, "TRAVEL_START": 3,
         "TRAVEL_END": 3, "DEPARTURE": 3, "QUEUE_ENTRY": 4, "SERVICE_START": 5}


def commit_key(event, plan, started_now):
    """Secondary order inside a timestamp. Dispatch is checked against the FCFS heap."""
    phase, kind = event.phase, event.event_type
    rank = (plan.patient_rank, plan.patient_id)
    if phase in (0, 1, 4):
        return (phase, event.station_id, *rank)
    if phase == 5:
        return (phase, event.station_id)
    if phase == 2:
        return (phase, *rank)
    if event.sim_time == plan.at:
        group = 2 if kind == "TRAVEL_END" else 1
    elif kind == "TRAVEL_END":
        group = 5 if event.patient_id in started_now else 0
    elif kind == "DEPARTURE":
        group = 3
    else:
        group = 4
    return (phase, group, *rank)


def audit_calendar(records, cfg, plans, observation_end):
    """Check raw timestamp buckets, FCFS selection, occupancy and centre accounting."""
    horizon = cfg.admission_horizon_minutes
    capacities = cfg.station_capacities
    queues = {s: [] for s in capacities}
    busy = dict.fromkeys(capacities, 0)
    intervals = []
    inside = set()
    present_at_cutoff = seq = 0
    previous = 0.

    def record_interval(start, end):
        if end > start:
            interval = dict(start_min=start, end_min=end, patients_in_centre=len(inside))
            for station in capacities:
                interval[f"queue_{station}"] = len(queues[station])
                interval[f"busy_{station}"] = busy[station]
            intervals.append(interval)

    for time, group in groupby(records, key=lambda e: e.sim_time):
        require(isfinite(time) and time >= previous, "I9: event clock")
        record_interval(previous, min(time, observation_end))
        previous = time
        started_now = set()
        last_key = ()
        for e in group:
            seq += 1
            kind, p, s = e.event_type, e.patient_id, e.station_id
            require(e.sequence_id == seq and e.phase == PHASE[kind],
                    f"I9: phase or sequence at event {seq}")
            if kind == "TRAVEL_START":
                started_now.add(p)
            key = commit_key(e, plans[p], started_now)
            require(key >= last_key, f"I9: simultaneous event order at {seq}")
            last_key = key
            if kind == "ARRIVAL":
                require(p not in inside and time <= horizon, "I7: admission")
                inside.add(p)
            elif kind == "ARRIVAL_REJECTED":
                require(time > horizon and p not in inside, "I7: rejected admission")
            else:
                require(p in inside, "I7: event outside admitted lifecycle")
            if kind == "DEPARTURE":
                inside.remove(p)
            elif kind == "QUEUE_ENTRY":
                heappush(queues[s], (time, plans[p].patient_rank, p))
            elif kind == "SERVICE_START":
                require(queues[s] and heappop(queues[s])[2] == p, "I6: FCFS order")
                busy[s] += 1
                require(busy[s] <= capacities[s], "I1: capacity exceeded")
            elif kind == "RESOURCE_RELEASE":
                busy[s] -= 1
                require(busy[s] >= 0, "I1: negative occupancy")
        for s in capacities:
            require(not queues[s] or busy[s] == capacities[s], "I6: idle capacity with waiters")
        if time <= horizon:
            present_at_cutoff = len(inside)
    require(not inside and not any(busy.values()) and not any(queues.values()), "I7: incomplete drain")
    record_interval(previous, observation_end)
    return intervals, present_at_cutoff


def patient_metrics(events, plan, cfg, durations, visits, travel_times):
    """Read one patient's raw subsequence in causal order without sorting."""
    package = plan.resolve_package(cfg)
    route = package.fixed_route
    position = 0
    state = None

    def take(kind, new_state):
        nonlocal position, state
        require(position < len(events), f"I8: missing {kind} for {plan.patient_id}")
        e = events[position]
        require(e.event_type == kind and e.prior_state == state and e.new_state == new_state,
                f"I2/I8/I9: expected {kind} for {plan.patient_id} at event {e.sequence_id}")
        position += 1
        state = new_state
        return e

    arrival = take("ARRIVAL", "ARRIVED").sim_time
    require(arrival == plan.at, "I7: scheduled arrival")
    ready = take("NEEDS_ROUTING", "NEEDS_ROUTING").sim_time
    require(ready == arrival, "I5: entry routing delay")
    waiting = service = travel = 0.
    completed = set()
    for i, s in enumerate(route):
        require(s in package.required_tests and s not in completed and
                all(a in completed for a, b in package.hard_precedence if b == s),
                "I3/I4: ineligible next station")
        decide = take("DECIDING", "DECIDING")
        choice = take("ROUTE_DECISION", "DECIDING")
        begin = take("TRAVEL_START", "TRAVELLING")
        end = take("TRAVEL_END", "TRAVELLING")
        entry = take("QUEUE_ENTRY", "WAITING")
        start = take("SERVICE_START", "IN_SERVICE")
        finish = take("SERVICE_END", "IN_SERVICE")
        completed.add(s)
        release = take("RESOURCE_RELEASE", "FINISHED" if completed == package.required_tests else "NEEDS_ROUTING")
        require(choice.recommended_station == choice.chosen_station == s, "I4: B0 fixed route")
        require(all(e.station_id == s for e in (begin, end, entry, start, finish, release)),
                "I4/I8: visit station")
        require(entry.visit_id and entry.resource_token_or_server_id and
                all((e.visit_id, e.resource_token_or_server_id) ==
                    (entry.visit_id, entry.resource_token_or_server_id) for e in (start, finish, release)),
                "I2/I8: visit or resource ownership")
        origin = route[i - 1] if i else ENTRY_LOCATION
        leg = travel_times[origin, s]
        require(decide.sim_time == choice.sim_time == begin.sim_time == ready and
                end.sim_time == ready + leg and entry.sim_time == end.sim_time <= start.sim_time,
                "I5: travel or wait")
        require(start.sim_time + durations[plan.patient_id, s] == finish.sim_time == release.sim_time,
                "I5: service duration")
        travel += end.sim_time - begin.sim_time
        waiting += start.sim_time - entry.sim_time
        service += finish.sim_time - start.sim_time
        visits.append(dict(patient_id=plan.patient_id, visit_id=entry.visit_id, station_id=s,
                           queue_entry_min=entry.sim_time, service_start_min=start.sim_time,
                           service_end_min=finish.sim_time, station_wait_min=start.sim_time-entry.sim_time))
        ready = release.sim_time
    departure = take("DEPARTURE", "FINISHED").sim_time
    require(completed == package.required_tests and position == len(events) and departure == ready,
            "I3/I7/I8: completion or post-departure activity")
    cycle = departure - arrival
    require(isclose(cycle, waiting + service + travel, abs_tol=1e-9, rel_tol=1e-9),
            f"Cycle decomposition for {plan.patient_id} at {departure}")
    return dict(patient_id=plan.patient_id, package=plan.package_name, arrival_min=arrival,
                departure_min=departure, total_wait_min=waiting, cycle_min=cycle,
                service_min=service, travel_min=travel, sex=plan.sex, planned_route=route)


def _cohort(patients):
    waits = [p["total_wait_min"] for p in patients]
    result = dict(patient_count=len(waits), p95_total_wait_min=_p95(waits))
    for source, name in (("total_wait_min", "total_wait_min"), ("cycle_min", "cycle_min"),
                         ("service_min", "total_service_min"), ("travel_min", "total_travel_min")):
        values = [p[source] for p in patients]
        result[f"sum_{name}"] = sum(values)
        result[f"mean_{name}"] = float(np.mean(values)) if values else None
    return result


def _p95(values):
    return float(np.percentile(values, 95, method="linear")) if values else None


def _visit_waits(waits):
    return dict(queue_entries=len(waits), sum_station_wait_min=sum(waits),
                mean_station_wait_min=float(np.mean(waits)) if waits else None,
                p95_station_wait_min=_p95(waits))


def _window(start, end, capacity):
    return dict(start_min=start, end_min=end, window_min=end-start,
                available_esu_min=capacity*(end-start), busy_esu_min=0.,
                queue_patient_min=0., max_queue_length=0)


def _integrate(window, dt, queue, busy):
    if dt > 0:
        window["busy_esu_min"] += dt * busy
        window["queue_patient_min"] += dt * queue
        window["max_queue_length"] = max(window["max_queue_length"], queue)


def _averages(window):
    length = window["window_min"]
    window["utilisation_pct"] = 100 * window["busy_esu_min"] / window["available_esu_min"] if length else None
    window["mean_queue_length"] = window["queue_patient_min"] / length if length else None


def _check_area(actual, expected, label):
    require(isclose(actual, expected, abs_tol=1e-8, rel_tol=1e-9),
            f"{label}: integrated {actual!r}, interval sum {expected!r}")


def _station_metrics(station, cap, horizon, end, intervals, visits):
    """Integrate post-bucket states; compare with independently reconstructed visits."""
    daily = _window(0., horizon, cap)
    periods = [_window(i*60., min((i+1)*60., horizon), cap) for i in range(ceil(horizon/60))]
    after = _window(horizon, end, cap)
    periods.append(after)
    for row in intervals:
        start, stop = row["start_min"], row["end_min"]
        queue, busy = row[f"queue_{station}"], row[f"busy_{station}"]
        _integrate(daily, min(stop, horizon) - min(start, horizon), queue, busy)
        while start < stop:
            i = int(start//60) if start < horizon else len(periods)-1
            next_boundary = min(stop, periods[i]["end_min"])
            _integrate(periods[i], next_boundary-start, queue, busy)
            start = next_boundary

    waits = [v["station_wait_min"] for v in visits]
    service = sum(v["service_end_min"] - v["service_start_min"] for v in visits)
    # Preserve V1.0's patient-order addition for its historical CSV projection.
    busy_open = 0.
    for visit in visits:
        busy_open += max(0., min(visit["service_end_min"], horizon) - visit["service_start_min"])
    busy_all = daily["busy_esu_min"] + after["busy_esu_min"]
    queue_all = daily["queue_patient_min"] + after["queue_patient_min"]
    _check_area(busy_all, service, f"{station} full-day busy ESU-minutes")
    _check_area(daily["busy_esu_min"], busy_open, f"{station} operating busy ESU-minutes")
    _check_area(after["busy_esu_min"], service - busy_open, f"{station} after-cutoff busy ESU-minutes")
    _check_area(queue_all, sum(waits), f"{station} full-day queue patient-minutes")
    daily.update(station_id=station, capacity=cap, completed_visits=len(visits), visit_operating_busy_esu_min=busy_open,
                 after_cutoff_busy_esu_min=after["busy_esu_min"], full_busy_esu_min=busy_all,
                 full_queue_patient_min=queue_all, **_visit_waits(waits))
    _averages(daily)

    by_period = defaultdict(list)
    for visit in visits:
        at = visit["queue_entry_min"]
        i = int(at//60) if at < horizon else len(periods)-1
        by_period[i].append(visit["station_wait_min"])
    for i, window in enumerate(periods):
        window.update(station_id=station, period="after_cutoff" if window is after else f"hour_{i+1}",
                      **_visit_waits(by_period[i]))
        _averages(window)
    return daily, periods


def _check_state_series(intervals, patients, visits, stations):
    """Reconstruct half-open occupations from visit and patient endpoints."""
    changes = defaultdict(lambda: defaultdict(int))

    def occupy(field, start, stop):
        if start < stop:
            changes[start][field] += 1
            changes[stop][field] -= 1

    for p in patients:
        occupy("patients_in_centre", p["arrival_min"], p["departure_min"])
    for v in visits:
        station = v["station_id"]
        occupy(f"queue_{station}", v["queue_entry_min"], v["service_start_min"])
        occupy(f"busy_{station}", v["service_start_min"], v["service_end_min"])
    state = {"patients_in_centre": 0}
    for station in stations:
        state[f"busy_{station}"] = state[f"queue_{station}"] = 0
    for row in intervals:
        start = row["start_min"]
        for field, delta in changes.get(start, {}).items():
            state[field] += delta
        for field, expected in state.items():
            if row[field] != expected:
                raise ValueError(f"{field} on [{start}, {row['end_min']}): "
                                 f"event state {row[field]}, interval reconstruction {expected}")


def _daily_tables(records, cfg, inputs):
    travel_times = inputs.travel_times(cfg)
    records = tuple(records)
    plans = {a.patient_id: a for a in inputs.arrivals}
    by_patient = defaultdict(list)
    for e in records:
        by_patient[e.patient_id].append(e)
    require(by_patient.keys() == plans.keys() and len(plans) == len(inputs.arrivals),
            "I7: arrival population mismatch")
    horizon = cfg.admission_horizon_minutes
    last = max((e.sim_time for e in records if e.event_type == "DEPARTURE"), default=0.)
    end = max(horizon, last)
    intervals, remaining = audit_calendar(records, cfg, plans, end)
    patients, visits = [], []
    for p, plan in plans.items():
        if plan.at > horizon:
            events = by_patient[p]
            require(len(events) == 1 and events[0].event_type == "ARRIVAL_REJECTED"
                    and events[0].sim_time == plan.at, "I7: rejection lifecycle")
        else:
            patients.append(patient_metrics(by_patient[p], plan, cfg, inputs.service_minutes, visits, travel_times))
    require(remaining == sum(p["departure_min"] > horizon for p in patients), "cutoff census mismatch")
    _check_state_series(intervals, patients, visits, cfg.station_capacities)
    area = sum((r["end_min"] - r["start_min"])*r["patients_in_centre"] for r in intervals)
    cohort = _cohort(patients)
    _check_area(area, cohort["sum_cycle_min"], "System population patient-minutes")
    per_station = defaultdict(list)
    for visit in visits:
        per_station[visit["station_id"]].append(visit)
    stations, hourly = [], []
    for station, cap in cfg.station_capacities.items():
        daily, periods = _station_metrics(station, cap, horizon, end, intervals, per_station[station])
        stations.append(daily)
        hourly.extend(periods)
    _check_area(sum(s["full_queue_patient_min"] for s in stations), cohort["sum_total_wait_min"],
                "System queue patient-minutes")
    _check_area(sum(s["full_busy_esu_min"] for s in stations), cohort["sum_total_service_min"],
                "System busy ESU-minutes")
    first = min((p["arrival_min"] for p in patients), default=None)
    system = dict(**cohort, admitted=len(patients), completed=sum(e.event_type == "DEPARTURE" for e in records),
                  released_visits=len(visits), patients_remaining_at_cutoff=remaining,
                  clearance_min=max(0., last-horizon), makespan_min=last-first if first is not None else 0.,
                  first_arrival_min=first, last_departure_min=last if patients else None,
                  after_cutoff_busy_esu_min=sum(s["after_cutoff_busy_esu_min"] for s in stations),
                  operating_busy_esu_min=sum(s["busy_esu_min"] for s in stations),
                  full_busy_esu_min=sum(s["full_busy_esu_min"] for s in stations),
                  full_queue_patient_min=sum(s["full_queue_patient_min"] for s in stations),
                  population_patient_min=area)
    names = ("Core", "Core + XR", "Core + US", "Core + XR + US") if isinstance(inputs, V11DayInputs) else cfg.packages
    packages = [dict(package=name, **_cohort([p for p in patients if p["package"] == name])) for name in names]
    return dict(patients=patients, visits=visits, packages=packages, stations=stations,
                hourly_stations=hourly, system=[system], intervals=intervals)


def analyse_day(records, cfg, inputs):
    """Preserve the V1.0 two-table interface, column order and units."""
    tables = _daily_tables(records, inputs.replay_config(cfg), inputs)
    system = tables["system"][0]
    keys = ("admitted", "released_visits", "mean_total_wait_min", "mean_cycle_min",
            "p95_total_wait_min", "patients_remaining_at_cutoff", "clearance_min")
    day = {key: system[key] for key in keys}
    for row in tables["stations"]:
        available = row["available_esu_min"]
        day[f"util_{row['station_id']}_pct"] = 100 * row["visit_operating_busy_esu_min"] / available if available else None
    return day, [{k: v for k, v in p.items() if k not in ("sex", "planned_route")} for p in tables["patients"]]


def _legacy_centre(cfg):
    """JSON-compatible settings for historical inputs that have no centre snapshot."""
    return dict(demand=cfg.arrival_rate_per_hour, cutoff=cfg.admission_horizon_minutes,
                capacities=dict(cfg.station_capacities), entry=cfg.entry_travel_minutes,
                inter_station=cfg.inter_station_travel_minutes, cv=cfg.service_cv,
                service_means=sorted((s, sex or "", m) for (s, sex), m in cfg.service_means_minutes.items()),
                packages={k: dict(required=sorted(v.required_tests), route=v.fixed_route,
                                  predecessors=sorted(v.hard_precedence)) for k, v in cfg.packages.items()},
                package_probabilities=dict(cfg.package_probabilities), sex_probabilities=dict(cfg.sex_probabilities))


def analyse_performance(records, inputs, *, scenario_id, cfg=None, replicate_key=None):
    """Return labelled row tables. Historical unversioned days need a supplied seed."""
    require(isinstance(scenario_id, str) and scenario_id.strip(), "Expected a nonempty scenario ID")
    cfg = inputs.replay_config(cfg)
    if isinstance(inputs, V11DayInputs):
        require(replicate_key is None or replicate_key == inputs.seed, "Conflicting replicate key")
        replicate_key = inputs.seed
        encoded = inputs.to_json()
        snapshot = json.loads(encoded)
    else:
        require(replicate_key is not None, "Historical inputs require an explicit replicate key")
        snapshot = dict(schema_version="model1/v1.0", seed=replicate_key,
                        arrivals=[vars(p) for p in inputs.arrivals],
                        service_minutes=sorted((p, s, x) for (p, s), x in inputs.service_minutes.items()))
        encoded = json.dumps(snapshot, sort_keys=True, allow_nan=False)
    settings = {k: snapshot[k] for k in ("schema_version", "centre_version", "centre", "profile",
                                          "rules", "travel") if k in snapshot}
    if "centre" not in settings:
        settings["centre"] = _legacy_centre(cfg)
    key = dict(scenario_id=scenario_id, replicate_key=replicate_key,
               config_id=sha256(json.dumps(settings, sort_keys=True).encode()).hexdigest(),
               input_id=sha256(encoded.encode()).hexdigest())
    tables = _daily_tables(records, cfg, inputs)
    return {table: [{**key, **row} for row in rows] for table, rows in tables.items()}

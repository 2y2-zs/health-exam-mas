"""Audit a Model 1 event trace and measure the complete admitted cohort."""
from collections import defaultdict
from heapq import heappop, heappush
from itertools import groupby
from math import isclose, isfinite

import numpy as np

from .model0 import ENTRY_LOCATION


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


def audit_calendar(records, cfg, plans):
    """Check raw timestamp buckets, FCFS selection, occupancy and centre accounting."""
    horizon = cfg.admission_horizon_minutes
    capacities = cfg.station_capacities
    queues = {s: [] for s in capacities}
    busy = dict.fromkeys(capacities, 0)
    area = dict.fromkeys(capacities, 0.)
    queued_minutes = patient_minutes = 0.
    inside = set()
    present_at_cutoff = seq = 0
    previous = 0.
    for time, group in groupby(records, key=lambda e: e.sim_time):
        require(isfinite(time) and time >= previous, "I9: event clock")
        dt = time - previous
        patient_minutes += dt * len(inside)
        for s in capacities:
            queued_minutes += dt * len(queues[s])
            area[s] += (min(horizon, time) - min(horizon, previous)) * busy[s]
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
    return area, queued_minutes, patient_minutes, present_at_cutoff


def patient_metrics(events, plan, cfg, durations, station_minutes, travel_times):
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
        station_minutes[s] += max(0., min(finish.sim_time, cfg.admission_horizon_minutes) - start.sim_time)
        ready = release.sim_time
    departure = take("DEPARTURE", "FINISHED").sim_time
    require(completed == package.required_tests and position == len(events) and departure == ready,
            "I3/I7/I8: completion or post-departure activity")
    cycle = departure - arrival
    require(isclose(cycle, waiting + service + travel, abs_tol=1e-9), "cycle decomposition")
    return dict(patient_id=plan.patient_id, package=plan.package_name, arrival_min=arrival,
                departure_min=departure, total_wait_min=waiting, cycle_min=cycle,
                service_min=service, travel_min=travel)


def analyse_day(records, cfg, inputs):
    cfg = inputs.replay_config(cfg)
    travel_times = inputs.travel_times(cfg)
    plans = {a.patient_id: a for a in inputs.arrivals}
    by_patient = defaultdict(list)
    for e in records:
        by_patient[e.patient_id].append(e)
    require(by_patient.keys() == plans.keys() and len(plans) == len(inputs.arrivals),
            "I7: arrival population mismatch")
    area, queue_area, centre_area, remaining = audit_calendar(records, cfg, plans)
    horizon = cfg.admission_horizon_minutes
    minutes = dict.fromkeys(cfg.station_capacities, 0.)
    patients = []
    for p, plan in plans.items():
        if plan.at > horizon:
            events = by_patient[p]
            require(len(events) == 1 and events[0].event_type == "ARRIVAL_REJECTED"
                    and events[0].sim_time == plan.at, "I7: rejection lifecycle")
        else:
            patients.append(patient_metrics(by_patient[p], plan, cfg, inputs.service_minutes, minutes, travel_times))
    waits = [p["total_wait_min"] for p in patients]
    cycles = [p["cycle_min"] for p in patients]
    require(isclose(queue_area, sum(waits), abs_tol=1e-8) and
            isclose(centre_area, sum(cycles), abs_tol=1e-8), "queue or population area mismatch")
    require(remaining == sum(p["departure_min"] > horizon for p in patients), "cutoff census mismatch")
    last = max((p["departure_min"] for p in patients), default=0.)
    day = dict(admitted=len(patients), released_visits=sum(e.event_type == "RESOURCE_RELEASE" for e in records),
               mean_total_wait_min=np.mean(waits) if waits else None,
               mean_cycle_min=np.mean(cycles) if cycles else None,
               p95_total_wait_min=np.percentile(waits, 95, method="linear") if waits else None,
               patients_remaining_at_cutoff=remaining, clearance_min=max(0., last-horizon))
    for s, cap in cfg.station_capacities.items():
        require(isclose(minutes[s], area[s], abs_tol=1e-8), f"{s}: busy interval area mismatch")
        day[f"util_{s}_pct"] = 100 * minutes[s] / (cap*horizon)
    return day, patients

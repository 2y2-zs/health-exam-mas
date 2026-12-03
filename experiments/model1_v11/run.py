"""Run the fixed Stage 6 design. Each archive member belongs to one scenario and seed."""
import argparse
import csv
import io
import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from health_exam_mas.model1_analysis import analyse_performance
from health_exam_mas.model1_config import default_model1_config
from health_exam_mas.model1_fcfs import run_model1_fcfs
from health_exam_mas.model1_spatial import T0, T1, generate_stage3_day_inputs
from health_exam_mas.model1_v11 import PatientRouteRules

SEEDS = range(61000, 61030)


@dataclass(frozen=True)
class Scenario:
    name: str
    demand: int = 35
    profile: str = "A1"
    route: str = "R1"
    us: float = .25
    cv: float = .2
    travel: str = "T1"
    ecg: int = 2

    def inputs(self, seed):
        cfg = default_model1_config(arrival_rate_per_hour=self.demand)
        cfg = replace(cfg, station_capacities={**cfg.station_capacities, "ECG": self.ecg},
                      service_cv=self.cv)
        return generate_stage3_day_inputs(cfg, seed, profile=self.profile,
                                          rules=PatientRouteRules(mode=self.route, us_probability=self.us),
                                          travel=T0 if self.travel == "T0" else T1)


E3 = [Scenario(f"E3-{profile}-{d}", demand=d, profile=profile)
      for d in (20, 35, 45) for profile in ("A0", "A1")]
E4 = [Scenario("E4-A2", profile="A2"), Scenario("E4-R0", route="R0"), Scenario("E4-R2", route="R2"),
      Scenario("E4-US50", us=.5), Scenario("E4-US75", us=.75), Scenario("E4-CV10", cv=.1),
      Scenario("E4-CV40", cv=.4), Scenario("E4-T0", travel="T0"), Scenario("E4-ECG3", ecg=3)]
DESIGN = E3 + E4


def csv_text(rows, omit=()):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, [k for k in rows[0] if k not in omit], extrasaction="ignore",
                            lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def write_member(archive, name, text):
    archive.writestr(ZipInfo(name), text, compress_type=ZIP_DEFLATED)


def run_scenario(scenario, out):
    target = out / f"{scenario.name}.zip"
    temp = target.with_suffix(".partial")
    with ZipFile(temp, "x") as archive:
        for seed in SEEDS:
            inputs = scenario.inputs(seed)
            log = run_model1_fcfs(day_inputs=inputs)
            tables = analyse_performance(log.records, inputs, scenario_id=scenario.name)
            system = tables["system"][0]
            if not (system["completed"] == system["admitted"] == len(tables["patients"]) and
                    system["released_visits"] == len(tables["visits"])):
                raise ValueError(f"Incomplete drain: {scenario.name}, {seed}")
            system.update(events=len(log.records), audit="passed")
            write_member(archive, f"{seed}/inputs.json", inputs.to_json())
            for table in ("patients", "visits"):
                write_member(archive, f"{seed}/{table}.csv", csv_text(tables[table],
                             omit=("scenario_id", "replicate_key", "config_id", "input_id")))
            daily = {key: tables[key] for key in ("system", "packages", "stations", "hourly_stations")}
            write_member(archive, f"{seed}/daily.json", json.dumps(daily, allow_nan=False))
    temp.rename(target)
    return scenario.name


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="New output directory")
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(args.workers) as pool:
        for name in pool.map(run_scenario, DESIGN, [args.out] * len(DESIGN)):
            print(name, flush=True)

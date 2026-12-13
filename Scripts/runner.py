"""SBRP Automated Experiment Runner.

Runs any subset (or all) of the 7 Python algorithms across selected test suites
(small, testver2, opt_10s, or all), saves every .out solution under:
    Output/<algorithm>/<suite>_<test>.out
and records full benchmark metrics (runtime, buses, service time, distance,
utilization, feasibility, oracle gap) into:
    Benchmark/results/<version>.csv
    Benchmark/results/<version>.json
    Benchmark/latest_benchmark.csv
"""

from __future__ import annotations

import argparse
import csv
import datetime
import json
import shutil
import time
from pathlib import Path
from typing import Callable, Dict, List, Tuple

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Algorithm.alns import solve as solve_alns
from Algorithm.common import (
    SBRPInstance,
    SBRPSolution,
    evaluate_solution,
    lexicographic_key,
    load_instance,
    load_solution,
    save_solution,
)
from Algorithm.greedy_nearest_neighbor import solve as solve_greedy_nn
from Algorithm.greedy_savings import solve as solve_greedy_savings
from Algorithm.ils_main import solve as solve_ils_main
from Algorithm.tabu_search import solve as solve_tabu
from Algorithm.tool_ortools_milp import solve as solve_ortools_milp
from Algorithm.tool_ortools_routing import solve as solve_ortools_routing
from Scripts.oracle import find_oracle_out

ALGORITHMS: Dict[str, Callable[[SBRPInstance, float, int], SBRPSolution]] = {
    "ils_main": solve_ils_main,
    "greedy_nearest_neighbor": solve_greedy_nn,
    "greedy_savings": solve_greedy_savings,
    "tool_ortools_routing": solve_ortools_routing,
    "tool_ortools_milp": solve_ortools_milp,
    "tabu_search": solve_tabu,
    "alns": solve_alns,
}


def discover_tests(test_root: Path, suite: str, filter_names: List[str] | None = None) -> List[Tuple[str, Path]]:
    """Return list of (suite_name, input_path) sorted cleanly."""
    suites = ["small", "testver2", "opt_10s"] if suite == "all" else [s.strip() for s in suite.split(",")]
    found: List[Tuple[str, Path]] = []
    for s in suites:
        s_dir = test_root / s
        if not s_dir.exists():
            continue
        files = sorted(list(s_dir.glob("*.inp")) + list(s_dir.glob("*.in")), key=lambda p: p.stem)
        for f in files:
            test_id = f"{s}_{f.stem}"
            if filter_names and (f.stem not in filter_names and test_id not in filter_names):
                continue
            found.append((s, f))
    return found


def run_benchmark(
    suite: str = "small",
    algo_names: List[str] | None = None,
    time_limit: float = 5.0,
    seed: int = 42,
    version: str = "v1_baseline",
    filter_tests: List[str] | None = None,
    test_root: str | Path = "Test",
    output_root: str | Path = "Output",
    benchmark_root: str | Path = "Benchmark",
) -> Path:
    """Execute algorithms over tests and save outputs + benchmark tables."""
    test_root_p = Path(test_root)
    output_root_p = Path(output_root)
    bench_root_p = Path(benchmark_root)
    (bench_root_p / "results").mkdir(parents=True, exist_ok=True)

    selected_algos = list(ALGORITHMS.keys()) if not algo_names else algo_names
    for a in selected_algos:
        if a not in ALGORITHMS:
            raise ValueError(f"Unknown algorithm '{a}'. Available: {list(ALGORITHMS.keys())}")

    tests = discover_tests(test_root_p, suite, filter_tests)
    if not tests:
        raise RuntimeError(f"No tests found for suite='{suite}' under {test_root_p}")

    print(
        f"=== Running SBRP Benchmark [{version}] ===\n"
        f"Suites/Tests: {len(tests)} | Algorithms: {len(selected_algos)} | "
        f"Time limit: {time_limit}s | Seed: {seed}\n"
    )

    records: List[Dict[str, object]] = []
    timestamp = datetime.datetime.now().isoformat(timespec="seconds")

    for suite_name, inp_path in tests:
        test_id = f"{suite_name}_{inp_path.stem}"
        print(f"--- Loading {test_id} ({inp_path.name}) ---", flush=True)
        inst = load_instance(inp_path)

        # Evaluate oracle if available
        oracle_path = find_oracle_out(inp_path)
        oracle_m = None
        if oracle_path is not None:
            oracle_m = evaluate_solution(inst, load_solution(oracle_path))

        for algo_name in selected_algos:
            solver_fn = ALGORITHMS[algo_name]
            t_start = time.perf_counter()
            try:
                sol = solver_fn(inst, time_limit, seed)
                runtime = sol.runtime_sec if sol.runtime_sec > 0 else (time.perf_counter() - t_start)
                out_file = output_root_p / algo_name / f"{test_id}.out"
                save_solution(sol, out_file)
                m = evaluate_solution(inst, sol)
                error_msg = ""
            except Exception as exc:
                runtime = time.perf_counter() - t_start
                m = {
                    "feasible": False,
                    "num_violations": 1,
                    "num_buses": -1,
                    "lower_bound_buses": inst.min_buses_lower_bound,
                    "total_service_time": -1.0,
                    "penalized_cost": -1.0,
                    "max_route_time": -1.0,
                    "time_limit_sec": inst.max_journey_time_sec,
                    "total_drive_dist": -1.0,
                    "total_walk_dist": -1.0,
                    "num_used_stops": -1,
                    "total_passengers": inst.total_passengers,
                    "avg_utilization_pct": 0.0,
                }
                error_msg = str(exc)

            # Oracle comparison
            oracle_buses = oracle_m["num_buses"] if oracle_m else ""
            oracle_time = oracle_m["total_service_time"] if oracle_m else ""
            bus_diff_oracle = (
                int(m["num_buses"]) - int(oracle_m["num_buses"])
                if (oracle_m and int(m["num_buses"]) >= 0)
                else ""
            )
            if oracle_m and float(oracle_m["total_service_time"]) > 0 and float(m["total_service_time"]) >= 0:
                gap_pct = round(
                    (float(m["total_service_time"]) - float(oracle_m["total_service_time"]))
                    / float(oracle_m["total_service_time"])
                    * 100.0,
                    2,
                )
                if not m["feasible"]:
                    verdict = "INVALID"
                elif lexicographic_key(m) < lexicographic_key(oracle_m):
                    verdict = "BETTER"
                elif lexicographic_key(m) > lexicographic_key(oracle_m):
                    verdict = "WORSE"
                else:
                    verdict = "EQUAL"
            else:
                gap_pct = ""
                verdict = "N/A"

            rec = {
                "version": version,
                "timestamp": timestamp,
                "suite": suite_name,
                "test_id": test_id,
                "num_stops": inst.num_stops,
                "num_addrs": inst.num_addrs,
                "total_passengers": inst.total_passengers,
                "capacity": inst.capacity,
                "lower_bound_buses": inst.min_buses_lower_bound,
                "algorithm": algo_name,
                "feasible": m["feasible"],
                "num_buses": m["num_buses"],
                "total_service_time": m["total_service_time"],
                "max_route_time": m["max_route_time"],
                "total_drive_dist": m["total_drive_dist"],
                "total_walk_dist": m["total_walk_dist"],
                "num_used_stops": m["num_used_stops"],
                "avg_utilization_pct": m["avg_utilization_pct"],
                "runtime_sec": round(runtime, 4),
                "oracle_buses": oracle_buses,
                "oracle_service_time": oracle_time,
                "bus_diff_vs_oracle": bus_diff_oracle,
                "time_gap_pct_vs_oracle": gap_pct,
                "verdict_vs_oracle": verdict,
                "error": error_msg,
            }
            records.append(rec)
            print(
                f"  {algo_name:<24s} | feas={str(m['feasible']):<5s} | "
                f"buses={m['num_buses']:>2}/{inst.min_buses_lower_bound:<2} | "
                f"time={m['total_service_time']:>8.1f}s | rt={runtime:>5.2f}s | oracle={verdict}",
                flush=True,
            )

    csv_path = bench_root_p / "results" / f"{version}.csv"
    json_path = bench_root_p / "results" / f"{version}.json"
    latest_csv = bench_root_p / "latest_benchmark.csv"

    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        writer.writeheader()
        writer.writerows(records)

    json_path.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    shutil.copy2(csv_path, latest_csv)

    print(f"\nSaved benchmark CSV : {csv_path}")
    print(f"Saved benchmark JSON: {json_path}")
    print(f"Updated latest CSV  : {latest_csv}")
    return csv_path


def main() -> None:
    parser = argparse.ArgumentParser(description="SBRP Automated Experiment Runner")
    parser.add_argument(
        "--suite",
        default="small",
        help="Test suite(s) to run: small, testver2, opt_10s, all, or comma-separated",
    )
    parser.add_argument(
        "--algos",
        default="all",
        help=f"Algorithms to run: 'all' or comma-separated from {list(ALGORITHMS.keys())}",
    )
    parser.add_argument(
        "--tests",
        default="",
        help="Optional comma-separated test stems or ids (e.g. 0,2,8 or small_0,testver2_0)",
    )
    parser.add_argument("--time-limit", "-t", type=float, default=5.0, help="Time limit per algo per test (sec)")
    parser.add_argument("--seed", "-s", type=int, default=42, help="Random seed")
    parser.add_argument("--version", "-v", default="v1_baseline", help="Benchmark version label")
    args = parser.parse_args()

    algo_list = None if args.algos == "all" else [a.strip() for a in args.algos.split(",") if a.strip()]
    test_list = [t.strip() for t in args.tests.split(",") if t.strip()] if args.tests else None

    run_benchmark(
        suite=args.suite,
        algo_names=algo_list,
        time_limit=args.time_limit,
        seed=args.seed,
        version=args.version,
        filter_tests=test_list,
    )


if __name__ == "__main__":
    main()

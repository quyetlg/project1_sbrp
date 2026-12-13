"""Greedy 1: Max-Coverage Set Cover + Farthest-First Nearest-Neighbor Routing.

Strategy:
  1. Bus Stop Selection: Classic Greedy Set Cover maximizing newly covered addresses
     and passengers (minimizing total stops to save fixed dwell time 15s/stop).
  2. Route Construction (Farthest-First Nearest Neighbor):
     - Start each new bus at the unrouted stop farthest from the school (open-start route),
       then greedily append the nearest feasible unrouted stop that respects both capacity
       and max journey time (m_t).
     - Allows split pickup when a stop's remaining passengers exceed remaining bus capacity,
       maximizing bus fill ratio to minimize total number of buses.
  3. Post-processing: Route consolidation (bus reduction) + intra-route 2-Opt polish.
"""

from __future__ import annotations

import argparse
import random
import time
from pathlib import Path
from typing import List, Tuple

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Algorithm.common import (
    EPS,
    Route,
    SBRPInstance,
    SBRPSolution,
    calc_route_time,
    evaluate_solution,
    greedy_set_cover,
    load_instance,
    optimize_route_2opt,
    save_solution,
    try_reduce_buses,
)


def solve(
    inst: SBRPInstance,
    time_limit: float = 10.0,
    seed: int = 42,
) -> SBRPSolution:
    """Solve SBRP using Max-Coverage Set Cover + Farthest-First Nearest Neighbor."""
    t0 = time.perf_counter()
    rng = random.Random(seed)
    m_t = inst.max_journey_time_sec

    _, assign, stop_demand = greedy_set_cover(inst, mode="max_coverage", rng=rng)
    rem_demand = dict(stop_demand)
    routes: List[Route] = []

    while any(v > 0 for v in rem_demand.values()):
        active = [s for s, d in rem_demand.items() if d > 0]
        # Seed new route with the unserved stop farthest from the school
        first_stop = max(active, key=lambda s: (float(inst.d_time[s, 0]), rem_demand[s]))
        take = min(rem_demand[first_stop], inst.capacity)
        route = Route(stops=[first_stop], weights=[take])
        rem_demand[first_stop] -= take

        # Greedily extend toward nearest feasible next stop
        while route.total_passengers < inst.capacity:
            cur_stop = route.stops[-1]
            free_cap = inst.capacity - route.total_passengers
            best_s = -1
            best_take = 0
            best_score = float("inf")

            for s, d in rem_demand.items():
                if d <= 0 or s in route.stops:
                    continue
                cand_take = min(d, free_cap)
                cand_stops = route.stops + [s]
                cand_weights = route.weights + [cand_take]
                cand_time = calc_route_time(inst, cand_stops, cand_weights)
                if cand_time <= m_t + EPS:
                    # Prefer short travel time from cur_stop and heading closer to school
                    score = float(inst.d_time[cur_stop, s]) + 0.15 * (
                        float(inst.d_time[s, 0]) - float(inst.d_time[cur_stop, 0])
                    )
                    if score < best_score:
                        best_score = score
                        best_s = s
                        best_take = cand_take

            if best_s == -1:
                break
            route.stops.append(best_s)
            route.weights.append(best_take)
            rem_demand[best_s] -= best_take

        ns, nw, _ = optimize_route_2opt(inst, route.stops, route.weights)
        routes.append(Route(stops=ns, weights=nw))

    sol = SBRPSolution(
        routes=routes,
        assign=assign,
        algorithm="greedy_nearest_neighbor",
    )
    sol = try_reduce_buses(inst, sol)
    sol.runtime_sec = time.perf_counter() - t0
    return sol


def main() -> None:
    parser = argparse.ArgumentParser(description="Greedy 1: Nearest Neighbor SBRP Solver")
    parser.add_argument("--input", "-i", required=True, help="Path to input .in/.inp file")
    parser.add_argument("--output", "-o", required=True, help="Path to output .out file")
    parser.add_argument("--time-limit", "-t", type=float, default=10.0)
    parser.add_argument("--seed", "-s", type=int, default=42)
    args = parser.parse_args()

    inst = load_instance(args.input)
    sol = solve(inst, time_limit=args.time_limit, seed=args.seed)
    save_solution(sol, args.output)
    metrics = evaluate_solution(inst, sol)
    print(
        f"[greedy_nearest_neighbor] {inst.name}: buses={metrics['num_buses']} "
        f"(LB={metrics['lower_bound_buses']}), service_time={metrics['total_service_time']:.1f}s, "
        f"feasible={metrics['feasible']}, runtime={sol.runtime_sec:.3f}s"
    )


if __name__ == "__main__":
    main()

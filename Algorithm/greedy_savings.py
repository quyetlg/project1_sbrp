"""Greedy 2: Min-Walk Set Cover + Clarke-Wright Open-Start Savings Routing.

Strategy:
  1. Bus Stop Selection: Greedy Set Cover balancing coverage count and short walking
     distance ('min_walk' mode).
  2. Route Construction (Open-Start Clarke-Wright Savings):
     - Start with one singleton route per stop chunk (s -> school 0).
     - For open-start routes ending at school 0, merging route A (... -> u -> 0) followed
       by route B (v -> ... -> 0) into (A + B -> 0) saves:
           saving(u, v) = d_time[u, 0] - d_time[u, v]
       (because u no longer drives directly to school 0; instead it drives to v).
     - Sort all positive/feasible savings descending and merge routes whenever capacity,
       max journey time (m_t), and no-duplicate-stop constraints hold.
     - This naturally reduces the number of buses AND total service time simultaneously.
  3. Post-processing: Bus consolidation + 2-Opt polish.
"""

from __future__ import annotations

import argparse
import random
import time
from pathlib import Path
from typing import Dict, List, Tuple

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Algorithm.common import (
    EPS,
    Route,
    SBRPInstance,
    SBRPSolution,
    build_stop_chunks,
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
    """Solve SBRP using Min-Walk Set Cover + Open-Start Clarke-Wright Savings."""
    t0 = time.perf_counter()
    rng = random.Random(seed)
    m_t = inst.max_journey_time_sec

    _, assign, stop_demand = greedy_set_cover(inst, mode="min_walk", rng=rng)
    chunks = build_stop_chunks(stop_demand, inst.capacity)

    # Initialize singleton routes: each chunk is its own route
    routes: Dict[int, Route] = {
        idx: Route(stops=[s], weights=[w]) for idx, (s, w) in enumerate(chunks)
    }

    # Precompute open-start savings between all ordered pairs of initial stops
    # Merging route ending at u with route starting at v saves d_time[u, 0] - d_time[u, v]
    n = len(chunks)
    savings: List[Tuple[float, int, int]] = []
    d_time = inst.d_time
    for i in range(n):
        u = chunks[i][0]
        t_u0 = float(d_time[u, 0])
        for j in range(n):
            if i == j:
                continue
            v = chunks[j][0]
            if u == v:
                continue
            sav = t_u0 - float(d_time[u, v])
            savings.append((sav, i, j))
    savings.sort(key=lambda x: -x[0])

    # Track which route each chunk currently belongs to, and whether it is head/tail
    owner = {i: i for i in range(n)}
    route_head = {i: i for i in range(n)}  # route_id -> head chunk id
    route_tail = {i: i for i in range(n)}  # route_id -> tail chunk id

    for sav, i, j in savings:
        ri = owner[i]
        rj = owner[j]
        if ri == rj:
            continue
        # Only merge tail of ri to head of rj
        if route_tail[ri] != i or route_head[rj] != j:
            continue
        rA = routes[ri]
        rB = routes[rj]
        if rA.total_passengers + rB.total_passengers > inst.capacity:
            continue
        # Ensure no duplicate stop on merged route
        if set(rA.stops) & set(rB.stops):
            continue
        merged_s = rA.stops + rB.stops
        merged_w = rA.weights + rB.weights
        if calc_route_time(inst, merged_s, merged_w) <= m_t + EPS:
            routes[ri] = Route(stops=merged_s, weights=merged_w)
            route_tail[ri] = route_tail[rj]
            for cid, rid in list(owner.items()):
                if rid == rj:
                    owner[cid] = ri
            del routes[rj]
            del route_head[rj]
            del route_tail[rj]

    final_routes: List[Route] = []
    for r in routes.values():
        ns, nw, _ = optimize_route_2opt(inst, r.stops, r.weights)
        final_routes.append(Route(stops=ns, weights=nw))

    sol = SBRPSolution(
        routes=final_routes,
        assign=assign,
        algorithm="greedy_savings",
    )
    sol = try_reduce_buses(inst, sol)
    sol.runtime_sec = time.perf_counter() - t0
    return sol


def main() -> None:
    parser = argparse.ArgumentParser(description="Greedy 2: Clarke-Wright Savings SBRP Solver")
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
        f"[greedy_savings] {inst.name}: buses={metrics['num_buses']} "
        f"(LB={metrics['lower_bound_buses']}), service_time={metrics['total_service_time']:.1f}s, "
        f"feasible={metrics['feasible']}, runtime={sol.runtime_sec:.3f}s"
    )


if __name__ == "__main__":
    main()

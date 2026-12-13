"""Tool 2: Google OR-Tools Linear Solver (SCIP MILP) for SBRP.

Implements two exact MILP modes using ortools.linear_solver.pywraplp (SCIP):
  1. Exact Routing MILP (for small instances where active stops <= 25):
     - First solves Exact Set Covering MILP to select minimum number of bus stops
       (reducing dwell time and routing graph size).
     - Then solves an Exact Open-Start Capacitated VRP MILP with MTZ time-flow
       subtour elimination, capacity constraints, max journey time constraint (m_t),
       and lexicographic objective:
           min  W * sum(u_k) + sum(service_time_k)
  2. Exact Set Cover MILP + OR-Tools/Savings Routing (for medium/large instances
     where full VRP MILP has O(K * N^2) binary variables exceeding practical time limits):
     - Solves Exact Minimum-Stop Set Cover MILP with SCIP (fast even for 1000+ stops!).
     - Routes the optimal stop set using Open-Start Savings + 2-Opt + Bus Reduction.
"""

from __future__ import annotations

import argparse
import random
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from ortools.linear_solver import pywraplp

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


def solve_exact_set_cover_milp(
    inst: SBRPInstance,
    time_limit_sec: float = 5.0,
) -> Tuple[List[int], List[int], Dict[int, int], str]:
    """Solve Minimum-Stop Set Cover exactly via OR-Tools SCIP MILP."""
    solver = pywraplp.Solver.CreateSolver("SCIP")
    if solver is None:
        solver = pywraplp.Solver.CreateSolver("CBC")
    if solver is None:
        active, assign, dem = greedy_set_cover(inst, mode="max_coverage")
        return active, assign, dem, "greedy_fallback"

    solver.SetTimeLimit(int(max(1, time_limit_sec * 1000)))

    # Only include candidate stops that cover at least one address
    cand_stops = [s for s in range(1, inst.num_stops) if inst.stop_feasible_addrs[s]]
    y = {s: solver.BoolVar(f"y_{s}") for s in cand_stops}

    # Every address must be covered by at least one selected stop
    for a in range(inst.num_addrs):
        f_stops = [st for st, _, _ in inst.addr_feasible_stops[a] if st in y]
        if f_stops:
            solver.Add(solver.Sum(y[s] for s in f_stops) >= 1)

    # Minimize number of selected stops (tiny tie-breaker by proximity to school)
    obj = solver.Objective()
    for s in cand_stops:
        obj.SetCoefficient(y[s], 1.0 + 1e-6 * float(inst.d_time[s, 0]))
    obj.SetMinimization()

    status = solver.Solve()
    if status not in (pywraplp.Solver.OPTIMAL, pywraplp.Solver.FEASIBLE):
        active, assign, dem = greedy_set_cover(inst, mode="max_coverage")
        return active, assign, dem, "greedy_fallback"

    selected_set = {s for s in cand_stops if y[s].solution_value() > 0.5}
    assign: List[int] = [0] * inst.num_addrs
    stop_demand: Dict[int, int] = {}
    for a in range(inst.num_addrs):
        chosen = -1
        for st, _, _ in inst.addr_feasible_stops[a]:
            if st in selected_set:
                chosen = st
                break
        if chosen == -1:
            chosen = inst.addr_feasible_stops[a][0][0]
        assign[a] = chosen
        stop_demand[chosen] = stop_demand.get(chosen, 0) + int(inst.addr_passengers[a])

    active_stops = sorted(s for s, d in stop_demand.items() if d > 0)
    stop_demand = {s: stop_demand[s] for s in active_stops}
    tag = "OPTIMAL" if status == pywraplp.Solver.OPTIMAL else "FEASIBLE"
    return active_stops, assign, stop_demand, tag


def _solve_exact_routing_milp(
    inst: SBRPInstance,
    chunks: List[Tuple[int, int]],
    assign: List[int],
    time_limit_sec: float,
) -> Optional[Tuple[SBRPSolution, str]]:
    """Exact Open-Start Capacitated VRP MILP with MTZ time-flow constraints."""
    solver = pywraplp.Solver.CreateSolver("SCIP")
    if solver is None:
        solver = pywraplp.Solver.CreateSolver("CBC")
    if solver is None:
        return None

    solver.SetTimeLimit(int(max(1, time_limit_sec * 1000)))

    n = len(chunks)  # customer nodes 1..n; 0 = school (end), n+1 = virtual start
    school = 0
    vstart = n + 1
    nodes = list(range(1, n + 1))

    lb_k = inst.min_buses_lower_bound
    K = min(n, lb_k + 3)
    m_t = inst.max_journey_time_sec
    d_time = inst.d_time

    # Precompute dwell time for each chunk node
    dwell = {i: inst.sec_per_stop + inst.sec_per_passenger * chunks[i - 1][1] for i in nodes}
    weight = {i: chunks[i - 1][1] for i in nodes}
    stop_of = {i: chunks[i - 1][0] for i in nodes}

    # Variables
    u = [solver.BoolVar(f"u_{k}") for k in range(K)]
    z = {(i, k): solver.BoolVar(f"z_{i}_{k}") for i in nodes for k in range(K)}

    # Arc variables x[i, j, k]
    x = {}
    for k in range(K):
        for j in nodes:
            x[(vstart, j, k)] = solver.BoolVar(f"x_s_{j}_{k}")
            x[(j, school, k)] = solver.BoolVar(f"x_{j}_0_{k}")
        for i in nodes:
            for j in nodes:
                if i != j and stop_of[i] != stop_of[j]:
                    x[(i, j, k)] = solver.BoolVar(f"x_{i}_{j}_{k}")

    # Continuous arrival/departure time variables tau[i] (elapsed service time upon leaving i)
    tau = {i: solver.NumVar(0.0, m_t, f"tau_{i}") for i in nodes}

    # Symmetry breaking: u[0] >= u[1] >= ... >= u[K-1]
    for k in range(K - 1):
        solver.Add(u[k] >= u[k + 1])

    # Every chunk visited by exactly one bus
    for i in nodes:
        solver.Add(solver.Sum(z[(i, k)] for k in range(K)) == 1)

    # Flow conservation & capacity per bus
    for k in range(K):
        # Leave virtual start iff bus used
        solver.Add(solver.Sum(x[(vstart, j, k)] for j in nodes) == u[k])
        # Arrive at school iff bus used
        solver.Add(solver.Sum(x[(i, school, k)] for i in nodes) == u[k])
        # Capacity constraint
        solver.Add(solver.Sum(weight[i] * z[(i, k)] for i in nodes) <= inst.capacity * u[k])

        for i in nodes:
            in_edges = [x[(vstart, i, k)]] + [
                x[(p, i, k)] for p in nodes if (p, i, k) in x
            ]
            out_edges = [x[(i, school, k)]] + [
                x[(i, q, k)] for q in nodes if (i, q, k) in x
            ]
            solver.Add(solver.Sum(in_edges) == z[(i, k)])
            solver.Add(solver.Sum(out_edges) == z[(i, k)])

    # MTZ time-flow constraints (eliminate subtours AND enforce max journey time m_t)
    big_M = m_t + float(np.max(d_time)) + 500.0
    for i in nodes:
        # At first stop, elapsed time >= dwell[i]
        solver.Add(tau[i] >= dwell[i])
        # If i goes directly to school, tau[i] + d_time[stop(i), 0] <= m_t
        to_school = solver.Sum(x[(i, school, k)] for k in range(K))
        solver.Add(tau[i] + float(d_time[stop_of[i], 0]) * to_school <= m_t)

    for i in nodes:
        for j in nodes:
            if i == j or stop_of[i] == stop_of[j]:
                continue
            use_arc = solver.Sum(x[(i, j, k)] for k in range(K))
            travel = float(d_time[stop_of[i], stop_of[j]]) + dwell[j]
            solver.Add(tau[j] >= tau[i] + travel - big_M * (1.0 - use_arc))

    # Lexicographic objective: W * sum(u_k) + total service time
    W = m_t * (K + 2) + 10_000.0
    obj_terms = []
    for k in range(K):
        obj_terms.append(W * u[k])
        for i in nodes:
            obj_terms.append(dwell[i] * z[(i, k)])
            obj_terms.append(float(d_time[stop_of[i], 0]) * x[(i, school, k)])
        for i in nodes:
            for j in nodes:
                if (i, j, k) in x:
                    obj_terms.append(float(d_time[stop_of[i], stop_of[j]]) * x[(i, j, k)])

    solver.Minimize(solver.Sum(obj_terms))
    status = solver.Solve()
    if status not in (pywraplp.Solver.OPTIMAL, pywraplp.Solver.FEASIBLE):
        return None

    routes: List[Route] = []
    for k in range(K):
        if u[k].solution_value() < 0.5:
            continue
        # Reconstruct path from vstart -> ... -> school
        cur = -1
        for j in nodes:
            if x[(vstart, j, k)].solution_value() > 0.5:
                cur = j
                break
        r_stops: List[int] = []
        r_weights: List[int] = []
        visited = set()
        while cur != -1 and cur not in visited:
            visited.add(cur)
            r_stops.append(stop_of[cur])
            r_weights.append(weight[cur])
            if x[(cur, school, k)].solution_value() > 0.5:
                break
            nxt = -1
            for j in nodes:
                if (cur, j, k) in x and x[(cur, j, k)].solution_value() > 0.5:
                    nxt = j
                    break
            cur = nxt
        if r_stops:
            routes.append(Route(stops=r_stops, weights=r_weights))

    tag = "MILP_EXACT_OPTIMAL" if status == pywraplp.Solver.OPTIMAL else "MILP_EXACT_FEASIBLE"
    sol = SBRPSolution(
        routes=routes,
        assign=assign,
        algorithm="tool_ortools_milp",
        metadata={"milp_status": tag},
    )
    return sol, tag


def _route_chunks_savings(inst: SBRPInstance, chunks: List[Tuple[int, int]], assign: List[int]) -> SBRPSolution:
    """Open-start Clarke-Wright Savings routing for MILP-selected stops (used on large instances)."""
    m_t = inst.max_journey_time_sec
    n = len(chunks)
    routes: Dict[int, Route] = {
        idx: Route(stops=[s], weights=[w]) for idx, (s, w) in enumerate(chunks)
    }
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
            savings.append((t_u0 - float(d_time[u, v]), i, j))
    savings.sort(key=lambda x: -x[0])

    owner = {i: i for i in range(n)}
    head = {i: i for i in range(n)}
    tail = {i: i for i in range(n)}

    for _, i, j in savings:
        ri, rj = owner[i], owner[j]
        if ri == rj or tail[ri] != i or head[rj] != j:
            continue
        rA, rB = routes[ri], routes[rj]
        if rA.total_passengers + rB.total_passengers > inst.capacity:
            continue
        if set(rA.stops) & set(rB.stops):
            continue
        ms = rA.stops + rB.stops
        mw = rA.weights + rB.weights
        if calc_route_time(inst, ms, mw) <= m_t + EPS:
            routes[ri] = Route(stops=ms, weights=mw)
            tail[ri] = tail[rj]
            for cid, rid in list(owner.items()):
                if rid == rj:
                    owner[cid] = ri
            del routes[rj], head[rj], tail[rj]

    final_routes = []
    for r in routes.values():
        ns, nw, _ = optimize_route_2opt(inst, r.stops, r.weights)
        final_routes.append(Route(stops=ns, weights=nw))

    sol = SBRPSolution(routes=final_routes, assign=assign, algorithm="tool_ortools_milp")
    return try_reduce_buses(inst, sol)


import numpy as np


def solve(
    inst: SBRPInstance,
    time_limit: float = 10.0,
    seed: int = 42,
    exact_vrp_max_chunks: int = 24,
) -> SBRPSolution:
    """Solve SBRP using OR-Tools SCIP MILP (Exact VRP MILP for small, Exact Set Cover MILP + Savings for large)."""
    t0 = time.perf_counter()

    # Step 1: Exact Minimum-Stop Set Cover MILP via SCIP
    sc_budget = min(4.0, max(1.0, time_limit * 0.35))
    _, assign, stop_demand, sc_tag = solve_exact_set_cover_milp(inst, time_limit_sec=sc_budget)
    chunks = build_stop_chunks(stop_demand, inst.capacity)

    remaining = max(1.0, time_limit - (time.perf_counter() - t0))

    # Step 2: Exact Routing MILP if problem size is tractable
    if len(chunks) <= exact_vrp_max_chunks:
        res = _solve_exact_routing_milp(inst, chunks, assign, time_limit_sec=remaining)
        if res is not None:
            sol, vrp_tag = res
            sol.metadata["set_cover_milp"] = sc_tag
            sol.metadata["routing_milp"] = vrp_tag
            sol.runtime_sec = time.perf_counter() - t0
            return sol

    # Step 2 (large instance fallback): Exact Set Cover MILP + Savings Routing
    sol = _route_chunks_savings(inst, chunks, assign)
    sol.algorithm = "tool_ortools_milp"
    sol.metadata["set_cover_milp"] = sc_tag
    sol.metadata["routing_milp"] = "DECOMPOSED_SAVINGS"
    sol.runtime_sec = time.perf_counter() - t0
    return sol


def main() -> None:
    parser = argparse.ArgumentParser(description="Tool 2: Google OR-Tools SCIP MILP SBRP Solver")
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
        f"[tool_ortools_milp] {inst.name}: buses={metrics['num_buses']} "
        f"(LB={metrics['lower_bound_buses']}), service_time={metrics['total_service_time']:.1f}s, "
        f"feasible={metrics['feasible']}, mode={sol.metadata.get('routing_milp')}, "
        f"runtime={sol.runtime_sec:.3f}s"
    )


if __name__ == "__main__":
    main()
